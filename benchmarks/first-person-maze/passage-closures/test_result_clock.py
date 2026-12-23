"""The photographed February clock rolls from 4:02:950 to 4:03:0 and 4:03:50."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from win_card import printed_clock


class ResultClockTests(unittest.TestCase):
    def test_unpadded_milliseconds_on_original_cadence(self):
        for raw, expected in (("4:02:950","4:02:950"), ("4:03:0","4:03:000"), ("4:03:50","4:03:050")):
            self.assertEqual(printed_clock("time: "+raw, "time"), expected)

    def test_original_three_digit_dot_and_both_labels(self):
        caption = "time: 0:19.025, high score: 0:18:5"
        self.assertEqual(printed_clock(caption, "time"), "0:19:025")
        self.assertEqual(printed_clock(caption, r"high\s*score"), "0:18:005")

    def test_unreadable_or_truncated_clock(self):
        for raw in ("4:03:", "4:03.5", "4:03:5000", "4:66:50"):
            self.assertIsNone(printed_clock("time: "+raw, "time"))
