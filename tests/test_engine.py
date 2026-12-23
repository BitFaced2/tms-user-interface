import tempfile
import unittest
from pathlib import Path

from tms.config import Settings
from tms.engine import Engine
from tms.state import State


class FakeConnections:
    def __init__(self):
        self.output = {"active": "1", "title": "Studio", "ad": None}
        self.switches = []
        self.failed = False

    def vmix(self):
        if self.failed:
            raise OSError("unavailable")
        return self.output

    def switch(self, target):
        self.switches.append(target)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state = State(Path(self.temp.name))
        self.io = FakeConnections()
        self.now = 0.0
        self.engine = Engine(Settings(dry_run=False, connection_key="a" * 24), self.state, self.io, lambda: self.now)

    def tearDown(self):
        self.state.close()
        self.temp.cleanup()

    def signal(self, state, source_ok=True, dry_run=False):
        return self.engine.accept_signal({"state": state, "source_ok": source_ok, "test_mode": dry_run})

    def test_playing_requests_original_ads_input_once(self):
        self.signal("playing")
        self.engine.server_tick()
        self.signal("playing")
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])

    def test_idle_waits_for_current_ad(self):
        self.io.output = {"active": "5", "title": "Ad", "ad": {"pos": 2000, "dur": 10000, "state": "Running", "title": "Ad"}}
        self.signal("idle")
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])
        self.assertTrue(self.state.snapshot()["waiting_for_ad"])
        self.io.output["ad"]["pos"] = 9400
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["1"])

    def test_source_failure_cancels_pending_return(self):
        self.test_idle_wait_setup()
        self.signal(None, source_ok=False)
        self.io.output["ad"]["pos"] = 9999
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])
        self.assertIsNone(self.engine.desired)
        self.assertIn("sender", self.state.snapshot()["warnings"])

    def test_idle_wait_setup(self):
        self.io.output = {"active": "5", "title": "Ad", "ad": {"pos": 2000, "dur": 10000, "state": "Running", "title": "Ad"}}
        self.signal("idle")
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])

    def test_missing_client_cancels_pending_switch(self):
        self.signal("playing")
        self.now = 46
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])
        self.assertEqual(self.state.snapshot()["client"], "unavailable")

    def test_vmix_failure_never_switches_anyway(self):
        self.signal("playing")
        self.io.failed = True
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])
        self.io.failed = False
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])
        self.signal("playing")
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])

    def test_test_mode_never_calls_switch(self):
        self.engine.settings.dry_run = True
        self.signal("playing", dry_run=True)
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])
        self.assertTrue(self.state.snapshot()["last_switch"]["simulated"])

    def test_test_sender_cannot_control_live_receiver(self):
        with self.assertRaises(ValueError):
            self.signal("playing", dry_run=True)
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])

    def test_stopped_engine_cannot_switch_or_accept_signals(self):
        self.signal("playing")
        self.engine.stop_event.set()
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])
        with self.assertRaises(ValueError):
            self.signal("idle")

    def test_status_does_not_claim_unverified_switch_succeeded(self):
        self.signal("playing")
        self.engine.server_tick()
        self.assertFalse(self.state.snapshot()["last_switch"]["verified"])
        self.assertEqual(self.state.snapshot()["active_input"], "1")
        self.now = 3
        self.engine.server_tick()
        self.assertIn("switch", self.state.snapshot()["warnings"])
        self.io.output["active"] = "5"
        self.engine.server_tick()
        self.assertTrue(self.state.snapshot()["last_switch"]["verified"])
        self.assertNotIn("switch", self.state.snapshot()["warnings"])

    def test_manual_vmix_change_is_not_repeatedly_overridden(self):
        self.signal("playing")
        self.engine.server_tick()
        self.io.output["active"] = "3"
        self.signal("playing")
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])

    def test_heartbeat_does_not_issue_a_command(self):
        self.signal(None)
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])


class ClientRecoveryTests(unittest.TestCase):
    def test_failure_sends_health_only_and_recovery_waits_five_seconds(self):
        with tempfile.TemporaryDirectory() as directory:
            state = State(Path(directory))
            tick = [0]
            sent = []
            class ClockEvent:
                def is_set(self): return tick[0] >= 20
                def wait(self, seconds): tick[0] += 1
            class IO:
                def playout(self):
                    if tick[0] == 8:
                        raise OSError("unavailable")
                    return f"1\t{tick[0] * 1000}\tAd"
                def signal(self, command, source_ok):
                    sent.append((tick[0], command, source_ok))
                    return {"vmix": "connected"}
            engine = Engine(Settings(), state, IO(), lambda: tick[0])
            engine.stop_event = ClockEvent()
            engine.client_loop()
            self.assertIn((6, "playing", True), sent)
            self.assertIn((8, None, False), sent)
            self.assertFalse(any(command for tick, command, _ in sent if 8 <= tick < 15))
            self.assertIn((15, "playing", True), sent)
            state.close()


if __name__ == "__main__":
    unittest.main()
