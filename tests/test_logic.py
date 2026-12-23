import unittest

from tms.logic import AdGate, Confirmation, PlaybackDetector


class PlaybackTests(unittest.TestCase):
    def test_original_moving_then_two_frozen_polls(self):
        detector = PlaybackDetector(2)
        states = [detector.read(f"1\t{position}\tAd\tArtist") for position in (0, 1000, 2000, 2000, 2000, 3000)]
        self.assertEqual(states, ["idle", "playing", "playing", "playing", "idle", "playing"])

    def test_invalid_position_resets_detector(self):
        detector = PlaybackDetector()
        detector.read("1\t1")
        self.assertEqual(detector.read("1\t2"), "playing")
        self.assertEqual(detector.read("no player"), "idle")
        self.assertEqual(detector.read("1\t1000"), "idle")
        self.assertEqual(detector.read("1\t2000"), "playing")

    def test_confirmation_preserves_five_second_delay(self):
        confirmation = Confirmation(5)
        self.assertIsNone(confirmation.read("playing", 0))
        self.assertIsNone(confirmation.read("playing", 4.99))
        self.assertEqual(confirmation.read("playing", 5), "playing")
        self.assertEqual(confirmation.read("idle", 6), "playing")
        self.assertEqual(confirmation.read("idle", 11), "idle")

    def test_failure_reset_requires_fresh_confirmation(self):
        confirmation = Confirmation(5)
        confirmation.read("playing", 0)
        confirmation.read("playing", 5)
        confirmation.reset()
        self.assertIsNone(confirmation.read("playing", 100))
        self.assertIsNone(confirmation.read("playing", 104.9))
        self.assertEqual(confirmation.read("playing", 105), "playing")

    def test_updated_detector_uses_three_frozen_polls(self):
        detector = PlaybackDetector()
        states = [detector.read(f"1\t{position}") for position in (0, 500, 500, 500, 500, 1000)]
        self.assertEqual(states, ["idle", "playing", "playing", "playing", "idle", "playing"])

    def test_updated_delays_enter_ads_immediately_but_hold_idle_eight_seconds(self):
        confirmation = Confirmation(0, 8)
        self.assertEqual(confirmation.read("playing", 1), "playing")
        self.assertEqual(confirmation.read("idle", 2), "playing")
        self.assertEqual(confirmation.read("idle", 9.99), "playing")
        self.assertEqual(confirmation.read("idle", 10), "idle")
        self.assertEqual(confirmation.read("playing", 10.1), "playing")

    def test_short_idle_gap_does_not_confirm_a_studio_return(self):
        confirmation = Confirmation(0, 8)
        self.assertEqual(confirmation.read("playing", 0), "playing")
        self.assertEqual(confirmation.read("idle", 1), "playing")
        self.assertEqual(confirmation.read("playing", 8.9), "playing")
        self.assertEqual(confirmation.read("idle", 10), "playing")
        self.assertEqual(confirmation.read("idle", 17.9), "playing")
        self.assertEqual(confirmation.read("idle", 18), "idle")

    def test_updated_idle_start_and_recovery_require_fresh_delay(self):
        confirmation = Confirmation(0, 8)
        self.assertIsNone(confirmation.read("idle", 0))
        self.assertIsNone(confirmation.read("idle", 7.9))
        self.assertEqual(confirmation.read("idle", 8), "idle")
        confirmation.reset()
        self.assertIsNone(confirmation.read("idle", 100))
        self.assertIsNone(confirmation.read("idle", 107.9))
        self.assertEqual(confirmation.read("idle", 108), "idle")


class AdGateTests(unittest.TestCase):
    def ad(self, **changes):
        return {"pos": 1000, "dur": 10000, "state": "Running", "title": "Advert", **changes}

    def test_original_ad_start_grace(self):
        self.assertTrue(AdGate().ready(self.ad(pos=100), 0))
        self.assertFalse(AdGate().ready(self.ad(pos=101), 0))

    def test_original_end_margin(self):
        gate = AdGate()
        self.assertFalse(gate.ready(self.ad(), 0))
        self.assertFalse(gate.ready(self.ad(pos=9299), 8))
        self.assertTrue(gate.ready(self.ad(pos=9300), 8.3))

    def test_original_next_item_or_position_reset(self):
        for changes in ({"title": "Next"}, {"pos": 0}):
            with self.subTest(changes=changes):
                gate = AdGate()
                gate.ready(self.ad(), 0)
                self.assertTrue(gate.ready(self.ad(**changes), 1))

    def test_original_no_ad_paused_unknown_duration(self):
        for ad in (None, self.ad(state="Paused"), self.ad(dur=0)):
            self.assertTrue(AdGate().ready(ad, 0))

    def test_original_deadline_safety_net(self):
        gate = AdGate()
        gate.ready(self.ad(), 0)
        self.assertFalse(gate.ready(self.ad(), 14))
        self.assertTrue(gate.ready(self.ad(), 14.01))

    def test_cancellation_clears_ad_wait(self):
        gate = AdGate()
        gate.ready(self.ad(), 0)
        gate.reset()
        self.assertIsNone(gate.hold)


if __name__ == "__main__":
    unittest.main()
