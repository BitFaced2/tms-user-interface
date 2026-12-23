"""Broadcast failure/recovery scenarios, with virtual time and loopback equipment."""
import socket
import tempfile
import time
import unittest
from pathlib import Path

from simulator import BroadcastSimulator
from tms.config import Settings
from tms.engine import Engine
from tms.state import State


class VirtualVmix:
    def __init__(self):
        self.active = "1"
        self.ad_position = 2000
        self.switches = []
        self.fail_read = False
        self.fail_acknowledgment = False
        self.before_read = lambda: None

    def vmix(self):
        self.before_read()
        if self.fail_read:
            raise OSError("Simulated disconnect")
        return {"active": self.active, "title": "Studio" if self.active == "1" else "Ad",
                "ad": None if self.active != "5" else {"pos": self.ad_position, "dur": 10000, "title": "Ad", "state": "Running"}}

    def switch(self, target):
        self.switches.append(target)
        self.active = target
        if self.fail_acknowledgment:
            raise TimeoutError("The switch happened but its response was lost")


class BroadcastScenarioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state = State(Path(self.temp.name))
        self.io = VirtualVmix()
        self.now = 0.0
        self.engine = Engine(Settings(), self.state, self.io, lambda: self.now)

    def tearDown(self):
        self.state.close()
        self.temp.cleanup()

    def signal(self, state, source_ok=True):
        self.engine.accept_signal({"state": state, "source_ok": source_ok, "test_mode": False})

    def begin_break(self):
        self.signal("playing")
        self.engine.server_tick()
        self.engine.server_tick()  # Observe the requested switch.
        self.assertEqual(self.io.active, "5")

    def wait_for_ad(self):
        self.begin_break()
        self.signal("idle")
        self.engine.server_tick()
        self.assertTrue(self.state.snapshot()["waiting_for_ad"])

    def test_twenty_five_complete_breaks_without_duplicate_switches(self):
        for _ in range(25):
            self.io.ad_position = 2000
            self.wait_for_ad()
            self.signal("idle")  # A resend must not reset the ad-end gate.
            self.engine.server_tick()
            self.assertEqual(self.io.active, "5")
            self.io.ad_position = 9500
            self.engine.server_tick()
            self.engine.server_tick()
            self.assertEqual(self.io.active, "1")
            self.assertTrue(self.state.snapshot()["last_switch"]["verified"])
            self.now += 10
        self.assertEqual(self.io.switches, ["5", "1"] * 25)

    def test_resumed_playback_cancels_a_pending_return(self):
        self.wait_for_ad()
        self.signal("playing")
        self.io.ad_position = 9999
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])
        self.assertFalse(self.state.snapshot()["waiting_for_ad"])

    def test_disconnect_does_not_switch_even_after_old_ad_deadline(self):
        self.wait_for_ad()
        self.signal(None, source_ok=False)
        self.now = 100
        self.io.ad_position = 9999
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])
        self.assertIsNone(self.engine.desired)

    def test_heartbeat_recovery_does_not_replay_discarded_studio_request(self):
        self.wait_for_ad()
        self.signal(None, source_ok=False)
        self.io.ad_position = 9999
        self.signal(None)
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])
        self.signal("idle")
        self.engine.server_tick()
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5", "1"])

    def test_signal_expiry_is_rechecked_after_a_slow_status_read(self):
        self.signal("playing")
        self.io.before_read = lambda: setattr(self, "now", 46)
        self.engine.server_tick()
        self.assertEqual(self.io.switches, [])
        self.assertIn("sender", self.state.snapshot()["warnings"])

    def test_failed_vmix_read_cancels_ad_wait_until_a_fresh_state(self):
        self.wait_for_ad()
        self.io.fail_read = True
        self.engine.server_tick()
        self.io.ad_position = 9999
        self.io.fail_read = False
        self.signal(None)
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])
        self.signal("idle")
        self.engine.server_tick()
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5", "1"])

    def test_lost_acknowledgment_does_not_cause_blind_repeat_commands(self):
        self.io.fail_acknowledgment = True
        self.signal("playing")
        self.engine.server_tick()
        self.assertEqual(self.io.active, "5")
        self.assertIn("outcome is unknown", self.state.snapshot()["warnings"]["switch"])
        self.engine.server_tick()
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])
        self.assertEqual(self.state.snapshot()["active_input"], "5")

    def test_stopping_during_ad_wait_does_not_return_to_studio(self):
        self.wait_for_ad()
        self.engine.stop()
        self.io.ad_position = 9999
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])

    def test_wrong_test_mode_cancels_an_existing_request(self):
        self.wait_for_ad()
        with self.assertRaises(ValueError):
            self.engine.accept_signal({"state": "idle", "source_ok": True, "test_mode": True})
        self.io.ad_position = 9999
        self.engine.server_tick()
        self.assertEqual(self.io.switches, ["5"])


class SeparateComputerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.simulator = BroadcastSimulator()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        common = dict(connection_key="simulated-computer-pair-key", receiver_url=f"http://127.0.0.1:{port}",
                      listen_port=port, playout_url=self.simulator.url + "/playout", vmix_url=self.simulator.url + "/vmix",
                      poll_seconds=0.2, play_delay_seconds=0.2, idle_delay_seconds=0.2, resend_seconds=5, connection_timeout=15)
        self.sender_state = State(Path(self.temp.name) / "sender")
        self.receiver_state = State(Path(self.temp.name) / "receiver")
        self.sender = Engine(Settings(role="client", **common), self.sender_state)
        self.receiver = Engine(Settings(role="server", **common), self.receiver_state)

    def tearDown(self):
        self.sender.stop()
        self.receiver.stop()
        self.simulator.close()
        self.sender_state.close()
        self.receiver_state.close()
        self.temp.cleanup()

    def wait_for(self, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.05)
        self.fail("The simulated computer pair did not reach the expected state.")

    def test_stopping_sender_cancels_receiver_pending_return(self):
        self.receiver.launch()
        self.sender.launch()
        self.wait_for(lambda: self.simulator.snapshot()["active"] == "5")
        self.simulator.configure({"playing": False})
        self.wait_for(lambda: self.receiver_state.snapshot()["waiting_for_ad"])
        self.sender.stop()
        self.wait_for(lambda: self.receiver.desired is None)
        self.simulator.configure({"ad_position": 9999})
        self.receiver.server_tick()
        self.assertEqual(self.simulator.snapshot()["active"], "5")
        self.assertEqual(len(self.simulator.snapshot()["switches"]), 1)
        self.assertIn("sender", self.receiver_state.snapshot()["warnings"])

    def test_malformed_vmix_response_prevents_live_switching(self):
        self.simulator.configure({"malformed_vmix": True})
        self.receiver.launch()
        self.sender.launch()
        self.wait_for(lambda: self.receiver.desired == "5")
        self.assertIn("vmix", self.receiver_state.snapshot()["warnings"])
        self.assertEqual(self.simulator.snapshot()["switches"], [])
        self.assertIsNone(self.receiver_state.snapshot()["active_input"])


if __name__ == "__main__":
    unittest.main()
