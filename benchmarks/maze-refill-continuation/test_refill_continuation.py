import unittest
from types import SimpleNamespace

from agent import DungeonNavigator, dungeon_refill_pair


def observation(frame, tool='press_key', **overrides):
    receipt = dict(tool=tool, frame=frame, ok=True, run_frame=frame-3, received_frame=frame-3)
    receipt.update(overrides)
    info = dict(width=1600, height=1000, grid_frames=4, fps=20, remaining_s=5)
    return SimpleNamespace(frame=frame, last_action=receipt, info=info)


class RefillContinuationTests(unittest.TestCase):
    def setUp(self):
        self.board = list('#' * 600)
        self.board[62:67] = '@b..>'
        self.state = (3, 62, 7, 47)

    def pair(self):
        return dungeon_refill_pair(observation(80), self.board, self.state, 'ArrowRight', 5)

    def test_cap_and_two_separate_pictured_arrivals(self):
        nav = DungeonNavigator()
        nav.corridor = self.pair()
        self.assertEqual(nav.corridor_action(observation(84), self.board, self.state), 'ArrowRight')
        self.board[62:65] = '.@.'
        self.assertEqual(nav.corridor_action(observation(88), self.board, (3,63,7,49)), 'skip')
        self.assertTrue(nav.corridor.saw_middle)
        self.board[63:65] = '.@'
        self.assertIsNone(nav.corridor_action(observation(92,'skip'), self.board, (3,64,7,48)))
        self.assertIsNone(nav.corridor)
        self.assertEqual(nav.corridor_retry, -1)

    def test_cannot_send_with_replaced_or_stale_receipt(self):
        for receipt in ({'replaced':True}, {'run_frame':80}, {'ok':False}, {'received_frame':85}):
            nav = DungeonNavigator()
            nav.corridor = self.pair()
            self.assertEqual(nav.corridor_action(observation(84, **receipt), self.board, self.state), 'skip')
            self.assertIsNone(nav.corridor)

    def test_wrong_resource_or_terrain_cancels_after_receipt(self):
        for extra, charge in ((False,48), (True,49)):
            nav = DungeonNavigator()
            nav.corridor = self.pair()
            self.assertEqual(nav.corridor_action(observation(84), self.board, self.state), 'ArrowRight')
            observed = list(self.board)
            observed[62:65] = '.@.'
            if extra:
                observed[65] = 'b'
            self.assertEqual(nav.corridor_action(observation(88), observed, (3,63,7,charge)), 'skip')
            self.assertIsNone(nav.corridor)

    def test_incomplete_board_and_near_flower_do_not_qualify(self):
        for mark in ('?', 'f'):
            self.board[65] = mark
            self.assertIsNone(self.pair())

    def test_two_equally_short_ways_from_battery_to_stairs(self):
        self.board[65:67] = '##'
        self.board[93:95] = '.>'
        self.assertIsNone(self.pair())
