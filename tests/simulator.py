"""Loopback-only broadcast simulator for tests; never included in the app build."""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit


class BroadcastSimulator:
    def __init__(self):
        self.lock = threading.RLock()
        self.reset()
        simulator = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                parts = urlsplit(self.path)
                query = parse_qs(parts.query)
                with simulator.lock:
                    if parts.path == "/playout":
                        if unquote(parts.query) != "c=GET CURRENT PLAYER POSITION_MS":
                            self.send_error(400)
                            return
                        if simulator.fail_playout:
                            self.send_error(503)
                            return
                        if simulator.playing:
                            simulator.position += 1000
                        body = f"1\t{simulator.position}\tSimulated advertisement\tTMS test".encode()
                    elif parts.path == "/vmix":
                        if simulator.fail_vmix:
                            self.send_error(503)
                            return
                        if "Function" in query:
                            simulator.active = query["Input"][0]
                            simulator.switches.append({"function": query["Function"][0], "input": simulator.active, "duration": query["Duration"][0]})
                        body = (f'<vmix><active>{simulator.active}</active><inputs>'
                                '<input number="1" title="Studio" state="Running"/>'
                                f'<input number="5" title="Simulated advertisement" state="Running" position="{simulator.ad_position}" duration="10000"/>'
                                '</inputs></vmix>').encode()
                        if simulator.malformed_vmix:
                            body = b"not valid vMix XML"
                    else:
                        self.send_error(404)
                        return
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def log_message(self, *_):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server.server_port}"

    def reset(self):
        with self.lock:
            self.position = 0
            self.active = "1"
            self.playing = True
            self.ad_position = 2000
            self.fail_playout = False
            self.fail_vmix = False
            self.malformed_vmix = False
            self.switches = []

    def configure(self, changes):
        with self.lock:
            for key, value in changes.items():
                if key not in {"playing", "ad_position", "fail_playout", "fail_vmix", "malformed_vmix"}:
                    raise ValueError("Unknown simulator control.")
                setattr(self, key, value)

    def snapshot(self):
        with self.lock:
            return {"active": self.active, "switches": list(self.switches), "playout_url": self.url + "/playout", "vmix_url": self.url + "/vmix"}

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
