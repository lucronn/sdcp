"""Check exact endpoints and empty gaps in the independent practice clock replay."""

import unittest

from check_cli import callback_time_in_frames


def intervals(pairs):
    return [dict(start_ns=a, end_ns=b) for a, b in pairs]


class RecordedIntervalsTest(unittest.TestCase):
    def test_boundaries_match_pairwise_intersections(self):
        frames = intervals([(2, 5), (5, 8), (11, 12), (15, 20)])
        points = intervals([(a, b) for a in range(23) for b in range(a, 23)])
        for point in points:
            expected = sum(
                max(
                    0,
                    min(point["end_ns"], row["end_ns"])
                    - max(point["start_ns"], row["start_ns"]),
                )
                for row in frames
            )
            self.assertEqual(callback_time_in_frames([point], frames), expected)
        self.assertEqual(callback_time_in_frames(points, []), 0)

    def test_reject_overlapping_frame_clocks(self):
        with self.assertRaises(AssertionError):
            callback_time_in_frames(intervals([(3, 6)]), intervals([(2, 5), (4, 7)]))


if __name__ == "__main__":
    unittest.main()
