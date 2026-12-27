"""Keep the ordinary charge route unless a battery pays for the whole detour."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from agent import DungeonNavigator, battery_flower_step, dungeon_charge_route, _waypoint_charge


def room():
    rows = [".........", "...f............", ".........######.", "##..b..@.######."]
    rows += ["###############."] * 6 + ["##############>."]
    return list("".join(row.ljust(30, "#") for row in rows).ljust(600, "#"))


class FlowerDetourTest(unittest.TestCase):
    def setUp(self):
        self.cells = room()
        self.player = self.cells.index("@")
        self.stairs = self.cells.index(">")

    def choice(self, charge=28, key="ArrowUp", seconds=30):
        return battery_flower_step(self.cells, self.player, self.stairs, charge, key, seconds)

    def test_one_more_battery_pays_for_six_steps(self):
        walls = bytes(tile == "#" for tile in self.cells)
        batteries = (self.cells.index("b"),)
        self.assertEqual(dungeon_charge_route(self.cells, self.player, self.stairs, 28), "ArrowUp")
        for destination, length in [(self.player - 30, 20), (self.player - 1, 26)]:
            budget, steps, *_ = _waypoint_charge(walls, batteries, destination, self.stairs, 27)
            self.assertEqual((budget, steps + 1), (8, length))
        self.assertEqual(self.choice(), "ArrowLeft")
        self.assertIsNone(self.choice(key="ArrowLeft"))

    def test_battery_must_cover_the_cost(self):
        self.cells[self.cells.index("b")] = "."
        self.assertIsNone(self.choice())
        self.cells[self.player - 4] = "b"
        self.assertIsNone(self.choice())

    def test_rescue_range_and_remaining_clock(self):
        self.assertIsNone(self.choice(charge=24))
        self.assertEqual(self.choice(charge=25), "ArrowLeft")
        self.assertEqual(self.choice(charge=34), "ArrowLeft")
        self.assertIsNone(self.choice(charge=35))
        self.assertIsNone(self.choice(seconds=5))
        self.assertIsNone(self.choice(seconds=10.4))
        self.assertEqual(self.choice(seconds=10.6), "ArrowLeft")

    def test_decline_adjacent_rewards_or_exit(self):
        for tile in "bf>":
            self.cells = room()
            if tile == ">":
                self.cells[self.stairs] = "."
                self.stairs = self.player + 1
            self.cells[self.player + 1] = tile
            self.assertIsNone(self.choice())

    def test_small_interception_gain_does_not_justify_six_moves(self):
        def score(destination, flower, limit):
            self.assertEqual(limit, 5)
            return .54 if destination == self.player - 1 else .40

        with patch("agent.flower_intercept_board", return_value=(None, score)):
            self.assertIsNone(self.choice())

    def decide(self, *, prior=76, receipt=True, score=6, seconds=30, chase=None):
        nav = DungeonNavigator()
        nav.room_memory.frame = prior
        hud = dict(floor=3, nutrients=2, score=score, battery=28)
        observed = SimpleNamespace(frame=80, elapsed_s=4, image=b"observed", info=dict(
            fps=20, grid_frames=4, remaining_s=seconds), last_action=dict(
            frame=80, run_frame=77, received_frame=77, ok=receipt, tool="skip"))
        with patch("agent.dungeon_scene", return_value=(self.cells, hud)), \
                patch.object(nav.chase, "decide", return_value=chase):
            action = nav.step(observed)
        return action.params.get("key"), nav

    def test_only_the_unclaimed_fallback_can_change(self):
        key, nav = self.decide()
        self.assertEqual(key, "ArrowLeft")
        self.assertIsNone(nav.corridor)
        self.assertEqual(nav.pending_move[1], self.player - 1)
        for args in (dict(prior=72), dict(receipt=False), dict(score=7), dict(seconds=5),
                     dict(seconds=float("nan")), dict(chase="ArrowUp")):
            with self.subTest(args=args):
                self.assertEqual(self.decide(**args)[0], "ArrowUp")
