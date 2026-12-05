import unittest

from safeplate.speech_gate import SpeechGate


class TestGate(unittest.TestCase):
    def test_confirmations_off_by_default(self):
        g = SpeechGate()
        self.assertFalse(g.allow("gesture", 10.0))
        self.assertTrue(SpeechGate(confirmations=True).allow("gesture", 10.0))

    def test_cooldown_and_no_queue(self):
        g = SpeechGate(confirmations=True)
        self.assertTrue(g.allow("gesture", 10.0))
        self.assertFalse(g.allow("gesture", 12.0))     # dropped, not delayed
        self.assertTrue(g.allow("gesture", 16.5))

    def test_tracking_loss_needs_persistence(self):
        g = SpeechGate()
        self.assertFalse(g.allow("lost", 5.0, lost_for_s=0.4))
        self.assertTrue(g.allow("lost", 6.0, lost_for_s=2.5))
        self.assertFalse(g.allow("lost", 8.0, lost_for_s=4.5))     # 20 s cooldown

    def test_high_priority_can_follow_quickly_but_low_cannot(self):
        g = SpeechGate(confirmations=True)
        self.assertTrue(g.allow("reminder", 10.0))
        self.assertFalse(g.allow("gesture", 10.5))                 # low priority right after: dropped
        self.assertTrue(g.allow("summary", 10.6))                  # higher priority: allowed

    def test_reset(self):
        g = SpeechGate()
        self.assertTrue(g.allow("reminder", 10.0))
        g.reset()
        self.assertTrue(g.allow("reminder", 10.1))


if __name__ == "__main__":
    unittest.main()
