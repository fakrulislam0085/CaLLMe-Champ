import unittest

from safeplate.eval import timer_vs_rhythm as tv


class TimerVsRhythm(unittest.TestCase):
    def test_timer_prompts_are_periodic_and_ignore_activity(self):
        p = tv.timer_prompts(100.0, 160.0, 15.0)
        self.assertEqual(p, [115.0, 130.0, 145.0, 160.0])

    def test_scoring_counts_inactivity_interruption_and_catches(self):
        truth = {"events": [{"t": 10.0, "cls": "hand"}, {"t": 14.0, "cls": "hand"}], "interruptions": [{"t_start": 30.0, "t_end": 34.0}]}
        s = tv.score([15.0, 32.0, 50.0], [True, False, False], truth, 60.0)
        self.assertEqual(s["prompts_total"], 3)
        self.assertEqual(s["short_interval_caught"], 1)      # 14 s gesture is <15 s after the 10 s one; prompt at 15 s
        self.assertEqual(s["prompts_in_interruption"], 1)
        self.assertEqual(s["prompts_in_inactivity"], 2)       # 32 s and 50 s follow no gesture
        self.assertEqual(s["explainable"], 1)

    def test_run_is_deterministic_and_activity_aware_prompts_less(self):
        a, b = tv.run(2, 15.0), tv.run(2, 15.0)
        self.assertEqual(a["mean_per_session"], b["mean_per_session"])
        m = a["mean_per_session"]
        self.assertLess(m["activity_aware"]["prompts_total"], m["fixed_timer"]["prompts_total"])
        self.assertEqual(m["activity_aware"]["prompts_in_interruption"], 0)


if __name__ == "__main__":
    unittest.main()
