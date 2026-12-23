import unittest
from unittest.mock import patch

import numpy as np
from agent import UnfamiliarGame
from disc_board import rgb_spread


class DiscOpeningTests(unittest.TestCase):
    def test_documented_disc_rules_do_not_start_other_games(self):
        reader = UnfamiliarGame()
        with patch.dict("sys.modules", {"corridor": None, "moving_lanes": None}):
            reader.configure(
                "click an empty square to place a disc", "as black, flip the most discs"
            )
        self.assertEqual(reader.discs.side, "black")

    def test_subsequent_briefs_reconfigure_the_correct_reader(self):
        reader = UnfamiliarGame()
        reader.configure("click an empty square to place a disc", "as black, flip the most discs")
        reader.configure("click an empty square to place a disc", "as white, flip the most discs")
        self.assertEqual(reader.discs.side, "white")
        reader.configure("arrow keys steer", "drive as far as possible")
        self.assertIsNone(reader.discs)
        self.assertIsNone(reader.lines)

    def test_complete_board_color_spread_straddles_both_thresholds(self):
        rgb = np.array(
            [[[93, 51, 70], [41, 81, 65], [20, 59, 53], [1, 39, 10], [255, 255, 255]]],
            dtype=np.int16,
        )
        np.testing.assert_array_equal(rgb_spread(rgb), rgb.max(axis=2) - rgb.min(axis=2))
