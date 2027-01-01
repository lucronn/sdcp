import unittest

from decision_clock import measure


def turn(frame, previous=None, tool="skip", **meta):
    return dict(frame=frame, elapsed_s=frame / 20, previous=previous,
                reply=dict(tool=tool, params={}, meta=meta))


class DecisionClockTests(unittest.TestCase):
    def test_arrival_equality_and_endpoints_are_separate(self):
        first = turn(8, tool="hold_keys", court_stroke=True, rail_recovery=True)
        second = turn(24, dict(frame=24, tool="hold_keys", received_frame=16, ok=True))
        report = measure([first, second], 1.6, 20, 4)
        self.assertEqual((report["expected_slots"], report["missed_slots"]), (7, 5))
        self.assertEqual(report["missing_by_preceding_reply"]["recovered_stroke"],
                         dict(before_reply_arrived=1, at_arrival_frame=1, after_reply_arrived=1))
        self.assertEqual(report["missing_by_clock"]["before_first_callback"], 1)
        self.assertEqual(report["missing_by_clock"]["after_last_callback"], 1)

    def test_absent_clock_preserves_acknowledgement_and_refusal_is_unattributed(self):
        rows = [turn(4), turn(12, dict(frame=12, tool="skip", ok=True)),
                turn(20, dict(frame=20, tool="skip", ok=False, received_frame=18))]
        report = measure(rows, 1.2, 20, 4)
        self.assertEqual((report["matched_followups"], report["timed_followups"]), (1, 0))
        self.assertEqual(report["missing_by_clock"]["without_matched_receipt"], 1)
        self.assertEqual(report["missing_by_clock"]["without_arrival_clock"], 1)

    def test_invalid_frame_order_and_terminal_callback_are_rejected(self):
        for frames in ((4, 4), (8, 4), (4, 9), (4, 20)):
            with self.subTest(frames=frames), self.assertRaises(ValueError):
                measure([turn(f) for f in frames], 1, 20, 4)

    def test_adjacent_grid_points_with_a_non_grid_terminal_frame(self):
        report = measure([turn(4), turn(8, dict(frame=8, tool="skip", ok=True, received_frame=5))],
                         0.5, 20, 4)
        self.assertEqual(report["missed_slots"], 0)
        self.assertEqual(report["timed_followups"], 1)


if __name__ == "__main__":
    unittest.main()
