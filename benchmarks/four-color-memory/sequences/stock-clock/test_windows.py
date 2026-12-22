import unittest

from reply_windows import reply_windows


def report(elapsed, applied, drawn=None):
    episode = {"elapsed_s": elapsed, "render_stats": {"game_s": elapsed}, "picture_stats": {"drawn": drawn}}
    return reply_windows(episode, 600, applied)


class ReplyWindowsTest(unittest.TestCase):
    def test_completed_game_with_one_missing_picture(self):
        row = report(600.0, 2999, 11999)
        self.assertEqual((row["final_frame"], row["slots_after_end"], row["unfilled_by_end"]), (12000, 0, 0))

    def test_early_end_before_next_apply_boundary(self):
        row = report(578.7, 2892, 11574)
        self.assertEqual((row["final_frame"], row["slots_after_end"], row["unfilled_by_end"]), (11574, 107, 0))

    def test_frame_on_either_side_of_first_apply_boundary(self):
        for seconds, reached in ((0.0, 0), (0.2, 0), (0.35, 0), (0.4, 1), (0.45, 1)):
            with self.subTest(seconds=seconds):
                self.assertEqual(report(seconds, 0)["reachable_slots"], reached)

    def test_reached_slot_without_an_applied_reply(self):
        self.assertEqual(report(600.0, 2998)["unfilled_by_end"], 1)

    def test_missing_or_inconsistent_evidence(self):
        for elapsed, applied in ((None, 0), (0.12, 0), (601, 0), (600, None), (0.4, 2), (True, 0)):
            with self.subTest(elapsed=elapsed, applied=applied):
                self.assertIn("unavailable", report(elapsed, applied))
        episode = {"elapsed_s": 578.7, "render_stats": {"game_s": 578.75}}
        self.assertIn("unavailable", reply_windows(episode, 600, 2892))
