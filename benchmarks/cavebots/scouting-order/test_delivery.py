"""Exercise the clock and action comparisons at a real kind of delivery gap."""

import unittest

from full_recordings import frame_clock
from measure import first_different


class Delivery(unittest.TestCase):
    def test_incomplete_camera_keeps_original_times(self):
        packets = [dict(recent=[[0.05, "first"], [0.15, "third"]])]
        with self.assertRaises(ValueError):
            frame_clock(packets)
        self.assertEqual(frame_clock(packets, allow_gaps=True), {1: "first", 3: "third"})

    def test_different_moves_after_a_missing_turn_have_no_shared_complete_history(self):
        rows = [{t: dict(frame=t, seconds=t/20, tool="skip", params={}) for t in ticks}
                for ticks in ((4, 12), (4, 8, 12))]
        packets = [{t: dict(recent=[[t/20, "picture"]], held={}, image="picture") for t in arm}
                   for arm in rows]
        rows[1][12]["tool"] = "click"
        difference = first_different(rows, packets)
        self.assertEqual(difference["frame"], 12)
        self.assertTrue(difference["same_input"])
        self.assertFalse(difference["same_history"])


if __name__ == "__main__":
    unittest.main()
