"""Background automation. Browser lifetime never controls the engine lifetime."""
import hmac
import json
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .logic import Confirmation, PlaybackDetector
from .network import Connections

# An ad switched away from below this percentage restarts at the next break.
MIN_AD_PERCENT = 90


class Receiver(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False


class Engine:
    def __init__(self, settings, state, connections=None, clock=time.monotonic):
        self.settings = settings
        self.state = state
        self.io = connections or Connections(settings)
        self.clock = clock
        self.stop_event = threading.Event()
        self.lock = threading.RLock()
        self.threads = []
        self.receiver = None
        self.started = clock()
        self.last_signal = None
        self.source_ok = False
        self.desired = None
        self.applied = None
        self.pending_verification = None
        self.cutoff = None  # ad that was switched away from, awaiting rewind

    def launch(self):
        try:
            if self.settings.role in ("both", "server"):
                self.receiver = Receiver((self.settings.listen_host, self.settings.listen_port), self.handler_type())
                self.spawn(self.receiver.serve_forever, "receiver")
                self.state.set(client="waiting", vmix="checking")
                self.spawn(self.server_loop, "vMix monitor")
            if self.settings.role in ("both", "client"):
                self.state.set(playout="checking", receiver="checking")
                self.spawn(self.client_loop, "PlayoutONE monitor")
            self.state.set(running=True, stopping=False)
            self.state.event("Automation started.")
        except Exception:
            self.stop()
            raise

    def spawn(self, target, name):
        def guarded():
            try:
                target()
            except Exception:
                self.state.warning("automation", f"The {name} stopped unexpectedly. Stop and restart automation; output is left unchanged.")
                self.stop_event.set()
        thread = threading.Thread(target=guarded, name=name, daemon=True)
        self.threads.append(thread)
        thread.start()

    def stop(self):
        self.stop_event.set()
        self.state.set(stopping=True)
        if self.receiver:
            self.receiver.shutdown()
            self.receiver.server_close()
        for thread in self.threads:
            if thread is not threading.current_thread():
                thread.join(timeout=5)
        if any(thread.is_alive() for thread in self.threads):
            raise RuntimeError("Automation is still stopping. Please wait and try again.")
        if self.settings.role == "client":
            try:
                # Tell the remote receiver to discard pending work when the operator stops the sender.
                self.io.signal(None, False)
            except Exception:
                pass  # Its existing signal timeout still applies if the link is unavailable.
        with self.lock:
            self.invalidate()
        self.state.set(running=False, stopping=False, playout="inactive", receiver="inactive", client="inactive", vmix="inactive", playback=None, requested=None, active_input=None, active_title=None, warnings={})
        self.state.event("Automation stopped. No output change was requested.")

    def invalidate(self):
        self.desired = None
        self.pending_verification = None
        self.state.set(requested=None, waiting_for_ad=False)

    def accept_signal(self, payload):
        if not isinstance(payload, dict) or set(payload) not in ({"state", "source_ok"}, {"state", "source_ok", "test_mode"}):
            raise ValueError("Invalid signal.")
        command = payload["state"]
        if command not in (None, "playing", "idle") or type(payload["source_ok"]) is not bool:
            raise ValueError("Invalid signal.")
        # Refuse simulated signals from old installations; never reinterpret them as live commands.
        if payload.get("test_mode", False) is not False:
            self.state.warning("sender", "The sender configuration is incompatible. Update both computers and restart automation. Output left unchanged.")
            with self.lock:
                self.source_ok = False
                self.invalidate()
            raise ValueError("Update both computers to a compatible version.")
        with self.lock:
            if self.stop_event.is_set():
                raise ValueError("Automation is stopping.")
            self.last_signal = self.clock()
            self.source_ok = payload["source_ok"]
            self.state.set(last_signal=datetime.now(timezone.utc).isoformat(), client="connected" if self.source_ok else "unavailable")
            if not self.source_ok:
                self.invalidate()
                self.state.warning("sender", "The sender is stopped or cannot read PlayoutONE. Output left unchanged; check the sender computer.")
            else:
                self.state.warning("sender", None)
                if command is not None:
                    target = self.settings.ads_input if command == "playing" else self.settings.studio_input
                    if target != self.desired:
                        self.state.event("Ads requested." if command == "playing" else "Studio requested.")
                    self.desired = target
                    self.state.set(requested=target)
            return {"accepted": True, "protocol": 1, "vmix": self.state.snapshot()["vmix"]}

    def handler_type(self):
        engine = self

        class Handler(BaseHTTPRequestHandler):
            def setup(self):
                super().setup()
                self.connection.settimeout(5)

            def reply(self, status, payload):
                data = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                try:
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def authorized(self):
                provided = self.headers.get("Authorization", "")
                expected = "Bearer " + engine.settings.connection_key
                if not hmac.compare_digest(provided.encode(), expected.encode()):
                    self.reply(401, {"error": "Connection key required."})
                    return False
                return True

            def do_GET(self):
                if not self.authorized():
                    return
                if self.path != "/status":
                    return self.reply(404, {"error": "Not found. Use the updated sender."})
                status = engine.state.snapshot()
                self.reply(200, {"protocol": 1, "running": status["running"], "vmix": status["vmix"], "client": status["client"], "active_input": status["active_input"], "requested": status["requested"]})

            def do_POST(self):
                if not self.authorized():
                    return
                if self.path != "/signal":
                    return self.reply(404, {"error": "Not found."})
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 2048:
                        raise ValueError("Invalid signal size.")
                    data = json.loads(self.rfile.read(length))
                    self.reply(200, engine.accept_signal(data))
                except (ValueError, TypeError, TimeoutError) as exc:
                    self.reply(400, {"error": str(exc)})

            def log_message(self, *_):
                pass

        return Handler

    def client_loop(self):
        detector = PlaybackDetector(self.settings.frozen_polls)
        confirmation = Confirmation(self.settings.play_delay_seconds, self.settings.idle_delay_seconds)
        sent_state = None
        last_send = float("-inf")
        last_heartbeat = float("-inf")
        previous_state = None
        while not self.stop_event.is_set():
            source_ok = False
            confirmed = None
            try:
                raw = self.io.playout()
                state = detector.read(raw)
                confirmed = confirmation.read(state, self.clock())
                source_ok = True
                self.state.set(playout="connected", playback=state)
                self.state.warning("playout", None)
                if previous_state != state:
                    self.state.event("PlayoutONE is playing." if state == "playing" else "PlayoutONE is idle.")
                    previous_state = state
            except Exception:
                detector = PlaybackDetector(self.settings.frozen_polls)
                confirmation.reset()
                sent_state = None
                previous_state = None
                self.state.set(playout="unavailable", playback=None)
                self.state.warning("playout", "PlayoutONE connection lost. Output left unchanged; check PlayoutONE and its address.")

            now = self.clock()
            due = confirmed is not None and (confirmed != sent_state or now - last_send >= self.settings.resend_seconds)
            # A health signal carries no stale playback command. Failed reads are reported immediately.
            if not self.stop_event.is_set() and (due or not source_ok or now - last_heartbeat >= 5):
                try:
                    remote = self.io.signal(confirmed if due else None, source_ok)
                    last_heartbeat = self.clock()
                    self.state.set(receiver="connected")
                    self.state.warning("receiver", None)
                    if self.settings.role == "client":
                        self.state.set(vmix=remote.get("vmix", "unknown"))
                        self.state.warning("vmix", None if remote.get("vmix") == "connected" else "The receiver cannot confirm vMix is available. Output left unchanged.")
                    if due:
                        sent_state = confirmed
                        last_send = self.clock()
                except Exception:
                    self.state.set(receiver="unavailable")
                    self.state.warning("receiver", "Receiver connection lost. Output left unchanged; check the address, connection key, and software versions on both computers.")
                    # Re-establish a fresh, stable source state before sending a recovered command.
                    confirmation.reset()
                    sent_state = None
                    last_heartbeat = float("-inf")
            self.stop_event.wait(self.settings.poll_seconds)

    def expire_signal(self, now):
        with self.lock:
            age = now - (self.last_signal if self.last_signal is not None else self.started)
            if age > self.settings.connection_timeout:
                self.source_ok = False
                self.invalidate()
                self.state.set(client="unavailable")
                self.state.warning("sender", "Sender connection lost. Output left unchanged; check the PlayoutONE computer.")
            return self.source_ok and self.last_signal is not None

    def reposition_ad(self):
        cutoff, self.cutoff = self.cutoff, None
        number = self.settings.ads_input
        try:
            self.io.command("Pause", Input=number)
            if cutoff["percent"] >= MIN_AD_PERCENT:
                # Played enough: move on, unless vMix already advanced by itself.
                if self.io.input_title(number) == cutoff["title"]:
                    self.io.command("NextItem", Input=number)
                message = "Ad played far enough; ready for the next break."
            else:
                message = f"Ad cut off at {int(cutoff['percent'])}%; it will restart next break."
            self.io.command("SetPosition", Input=number, Value=0)
            self.state.event(message)
        except Exception:
            self.state.event("Could not rewind the ad. Check the ads input in vMix.", "warning")

    def server_tick(self):
        self.expire_signal(self.clock())
        try:
            observed = self.io.vmix()
        except Exception:
            with self.lock:
                self.invalidate()
            self.state.set(vmix="unavailable", active_input=None, active_title=None)
            self.state.warning("vmix", "vMix status is unavailable. No switch will be requested; check vMix, its Web Controller, and the configured inputs.")
            return False
        self.state.set(vmix="connected", active_input=observed["active"], active_title=observed["title"])
        self.state.warning("vmix", None)
        with self.lock:
            now = self.clock()
            if self.pending_verification:
                target, requested_at = self.pending_verification
                if observed["active"] == target:
                    self.state.event(f"vMix confirmed input {target} is on air.")
                    self.state.set(last_switch={"input": target, "verified": True})
                    self.pending_verification = None
                    self.state.warning("switch", None)
                elif now - requested_at > 2:
                    self.state.warning("switch", f"vMix accepted a switch to input {target}, but its output has not confirmed the change. Check vMix.")
            if self.cutoff and now >= self.cutoff["due"] and observed["active"] != self.settings.ads_input:
                self.reposition_ad()
            if self.stop_event.is_set() or not self.expire_signal(now) or self.desired is None:
                return True
            want = self.desired
            if want == self.applied:
                return True
            if observed["active"] == want:
                self.applied = want
                return True
            ad = None
            if want == self.settings.studio_input:
                ad = observed["ad"]  # read just before switching away
            elif self.cutoff:
                self.reposition_ad()  # ads requested again before the rewind ran
            try:
                self.io.switch(want)
            except Exception:
                self.invalidate()
                self.state.warning("switch", "vMix did not acknowledge the switch. Its outcome is unknown; check the output. Waiting for fresh playback information.")
                return False
            self.pending_verification = (want, self.clock())
            if ad and ad["dur"] > 0:
                # Wait out the 500 ms fade so viewers do not see the ad jump.
                self.cutoff = {"due": self.clock() + 0.8, "title": ad["title"], "percent": 100 * ad["pos"] / ad["dur"]}
            self.state.event(f"Requested a fade to input {want}; awaiting vMix confirmation.")
            self.state.set(last_switch={"input": want, "verified": False})
            self.applied = want
            return True

    def server_loop(self):
        while not self.stop_event.is_set():
            healthy = self.server_tick()
            interval = 0.2 if healthy and self.cutoff else 1.0
            self.stop_event.wait(interval)
