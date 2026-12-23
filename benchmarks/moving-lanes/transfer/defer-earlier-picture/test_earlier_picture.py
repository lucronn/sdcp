"""The painted river keeps observing a hop on turns that need no route comparison."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from moving_lanes import LaneCrossing


class EarlierCamera(unittest.TestCase):
    def test_current_board_and_pending_hop_still_observed(self):
        for board, last_hop in ((None, 0.), (object(), 1.8)):
            with self.subTest(board_visible=board is not None):
                crossing = LaneCrossing(("up", "left", "right", "down"))
                crossing.painted = Mock()
                crossing.painted.read.return_value = board
                crossing.clock = Mock()
                crossing.traffic = Mock()
                crossing.last_hop = last_hop
                recent = [(1.85, b"earlier"), (2., b"current")]
                obs = SimpleNamespace(frames=recent, image=b"current", info={}, elapsed_s=2.)
                with patch("moving_lanes.half_image", return_value="current RGB") as decode:
                    self.assertEqual(crossing.decide(obs), ("skip", {}))
                decode.assert_called_once_with(obs.image)
                crossing.clock.observe.assert_called_once_with(crossing.painted, recent, .4)
                crossing.painted.read.assert_called_once_with("current RGB")
                crossing.traffic.record.assert_called_once_with(2., board)
