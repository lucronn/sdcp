import unittest
from agent import MazeReserves


def layout(line):
    return "#" * 30 + ("#" + line + "#").ljust(30, "#") + "#" * 540


class ShortCrossingTests(unittest.TestCase):
    def setUp(self):
        self.reserve = MazeReserves()
        self.board = layout("f...@>")
        self.args = (self.board, self.board.index("@"), self.board.index(">"))

    def test_preserves_supported_first_step_and_limits_excursion(self):
        for _ in range(5):
            self.assertEqual(self.reserve.pickup_approach(*self.args, 15, "ArrowLeft", "ArrowRight", 6), "ArrowLeft")
            self.assertTrue(self.reserve.taking_pickup_step)
        self.assertEqual(self.reserve.pickup_approach(*self.args, 15, "ArrowLeft", "ArrowRight", 6), "ArrowRight")

    def test_short_charge_and_unsupported_first_arrow_keep_crossing(self):
        for charge, proposed in ((9, "ArrowLeft"), (15, "ArrowDown")):
            self.assertEqual(self.reserve.pickup_approach(*self.args, charge, proposed, "ArrowRight", 6), "ArrowRight")
            self.assertIsNone(self.reserve.pursuit_left)

    def test_stairs_block_the_only_path_to_the_pickup(self):
        board = layout("@>..f")
        self.assertEqual(self.reserve.pickup_approach(board, board.index("@"), board.index(">"),
                                                     20, "ArrowLeft", "ArrowRight", 6), "ArrowRight")
        self.assertIsNone(self.reserve.pursuit_left)

    def test_reward_gap_and_room_change_end_the_opportunity(self):
        self.reserve.pickup_approach(*self.args, 15, "ArrowLeft", "ArrowRight", 6)
        self.assertEqual(self.reserve.pickup_approach(*self.args, 15, "ArrowLeft", "ArrowRight", 7), "ArrowRight")
        self.assertEqual(self.reserve.pursuit_left, 0)
        self.reserve.enter((4, self.board))
        self.assertIsNone(self.reserve.pursuit_left)
        self.reserve.pickup_approach(*self.args, 15, "ArrowLeft", "ArrowRight", 6)
        self.reserve.reset_chain()
        self.assertIsNone(self.reserve.target)
        self.assertIsNone(self.reserve.pursuit_left)

    def test_ordinary_player_keeps_existing_route_without_remembered_target(self):
        self.assertIsNone(self.reserve.route(*self.args, 15, "ArrowLeft", {}, 6))
