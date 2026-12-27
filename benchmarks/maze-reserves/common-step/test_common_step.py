"""Exercise the live decision path and reject unsupported steps at a fork."""
import unittest
from unittest.mock import patch

import agent
from test_harvest_step import line, observation, counters


def fork(tokens="@..f...>"):
    board = line(tokens)
    board[155:158] = list("...")
    return board


class CommonStep(unittest.TestCase):
    def plan(self, board, obs=None, charge=30):
        return agent.dungeon_flower_pair(obs or observation(40), board, (2, 124, 5, charge), "ArrowRight")

    def turn(self, frame, board, charge=30, food=5, **ack):
        obs = observation(frame, **ack)
        with patch("agent.dungeon_scene", return_value=(board, counters(charge, food))):
            action = self.nav.step(obs)
        return action.params.get("key", action.tool)

    def setUp(self):
        self.nav = agent.DungeonNavigator()

    def start(self):
        self.assertEqual(self.turn(40, fork()), "ArrowRight")
        self.assertIsInstance(self.nav.corridor, agent.DungeonFlowerPair)
        self.assertEqual(self.turn(44, fork()), "ArrowRight")
        self.assertTrue(self.nav.corridor.sent)

    def test_tie_below_the_target_allows_right(self):
        # If the flower falls to 157, Down is also shortest. It fails if the flower stays.
        pair = self.plan(fork())
        self.assertEqual((pair.middle, pair.end, pair.flower), (125, 126, 127))
        self.assertEqual(pair.second_key, "ArrowRight")

    def test_forced_corner_and_conflicting_routes(self):
        board = fork("@......>")
        board[156] = "f"
        self.assertIsNone(self.plan(board))
        board[155] = "#"
        self.assertEqual(self.plan(board).second_key, "ArrowRight")

    def test_competing_flower_staircase_or_battery(self):
        for board in (fork("@..f.f.>"), fork("@..f>..."), fork("@.bf...>"),
                      fork("@b.f...>"), fork("@..f?..>")):
            self.assertIsNone(self.plan(board))

    def test_needs_valid_clock_and_charge(self):
        self.assertIsNone(self.plan(fork(), charge=9))
        for key, value in (("remaining_s", .6), ("width", 0), ("grid_frames", 3), ("fps", 18)):
            obs = observation(40)
            obs.info[key] = value
            self.assertIsNone(self.plan(fork(), obs))
        self.assertIsNone(self.plan(fork(), observation(42)))

    def test_confirm_walk(self):
        self.start()
        self.assertEqual(self.turn(48, fork(".@..f..>"), 29), "skip")
        self.assertTrue(self.nav.corridor.saw_middle)
        self.turn(52, fork("..@..f.>"), 28, tool="skip")
        self.assertEqual(self.nav.corridor_retry, -1)

    def test_harvest_can_leave_flower_painted(self):
        self.start()
        self.assertEqual(self.turn(48, fork(".@f....>"), 29), "skip")
        self.assertTrue(self.nav.corridor.harvest)
        self.turn(52, fork(".@f....>"), 39, 6, tool="skip")
        self.assertEqual(self.nav.corridor_retry, -1)
        self.assertEqual(self.nav.harvest_order[:4], (125, 126, 2, 5))

    def test_changed_picture_and_bad_acknowledgment_do_not_send(self):
        for ack in (dict(dropped=True), dict(refused=True), dict(run_frame=40), dict(received_frame=46),
                    dict(replaced=True), dict(tool="skip"), dict(notice="late")):
            self.nav = agent.DungeonNavigator()
            self.turn(40, fork())
            self.assertEqual(self.turn(44, fork(), **ack), "skip")
            self.assertIsNone(self.nav.corridor)
        self.nav = agent.DungeonNavigator()
        self.turn(40, fork())
        self.assertEqual(self.turn(44, fork("@...f..>")), "skip")

    def test_missing_charge_or_position_cancels(self):
        for board, charge in ((fork(".@..f..>"), 28), (fork("..@.f..>"), 29), (fork(".@....f>"), 29)):
            self.nav = agent.DungeonNavigator()
            self.start()
            self.assertEqual(self.turn(48, board, charge), "skip")
            self.assertIsNone(self.nav.corridor)
            self.assertGreater(self.nav.corridor_retry, 48)

    def test_spurious_harvest_cannot_complete_a_walk(self):
        self.start()
        self.turn(48, fork(".@..f..>"), 29)
        self.assertEqual(self.turn(52, fork(".@.....>"), 39, 6, tool="skip"), "skip")
        self.assertGreater(self.nav.corridor_retry, 52)
