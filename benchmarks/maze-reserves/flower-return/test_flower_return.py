"""Exercise a visible junction where an empty round trip is about to repeat."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from agent import DungeonNavigator, DungeonReversals, dungeon_charge_route, flower_intercept_board


def junction():
    rows = ["####>"] + ["####."] * 5 + [".....", "............", "....@.f.....", "....."]
    return list("".join(row.ljust(30, "#") for row in rows).ljust(600, "#"))


def picture(frame, *, ok=True, remaining=60):
    return SimpleNamespace(frame=frame, elapsed_s=frame / 20, image=b"picture",
                           info=dict(fps=20, grid_frames=4, remaining_s=remaining),
                           last_action=dict(frame=frame, ok=ok, received_frame=frame-2,
                                            run_frame=frame-2, tool="skip"))


class FlowerReturnTests(unittest.TestCase):
    def setUp(self):
        self.cells = junction()
        self.start = self.cells.index("@")
        self.exit = self.cells.index(">")

    def history(self, charge=27, *, gap=False, ok=True, reward=False, walk=None, landed=True):
        walk = walk or DungeonReversals()
        walk.observe_camera(picture(64), 3, self.exit, 5, charge + 2, self.start)
        walk.observe_camera(picture(68), 3, self.exit, 5, charge + 2, self.start)
        walk.observe_camera(picture(72, ok=ok), 3, self.exit, 5, charge + 1, self.start - 30)
        if not gap:
            walk.observe_camera(picture(76), 3, self.exit, 5, charge + 1, self.start - 30)
        if landed:
            walk.observe_camera(picture(80), 3, self.exit, 6 if reward else 5, charge, self.start)
        return walk

    def pick(self, charge=27, move="ArrowUp", seconds=60, **kwargs):
        return self.history(charge, **kwargs).flower_after_return(
            self.cells, self.start, self.exit, charge, move, seconds)

    def test_change_only_another_trip_to_the_same_tile(self):
        self.assertEqual(dungeon_charge_route(self.cells, self.start, self.exit, 27), "ArrowUp")
        self.assertEqual(self.pick(), "ArrowRight")
        self.assertIsNone(self.pick(move="ArrowLeft"))
        self.assertIsNone(self.pick(gap=True))
        self.assertIsNone(self.pick(ok=False))
        self.assertIsNone(self.pick(reward=True))

    def test_wall_is_needed_beside_the_flower_approach(self):
        self.cells[self.start + 31] = "."
        self.assertIsNone(self.pick())
        self.cells[self.start + 31] = "#"
        for tile in ("b", "#", "f"):
            self.cells[self.start - 1] = tile
            self.assertIsNone(self.pick())

    def test_leave_nearby_stairs_alone(self):
        self.cells[self.exit] = "."
        self.exit = self.start - 90
        self.cells[self.exit] = ">"
        self.assertIsNone(self.pick())

    def test_enough_charge_and_decision_slots(self):
        self.assertIsNone(self.pick(charge=24))
        self.assertEqual(self.pick(charge=25), "ArrowRight")
        self.assertIsNone(self.pick(seconds=4.0))
        # One extra tile to reach the stairs leaves only 14 charge after the approach.
        self.cells[self.exit] = "."
        self.exit += 1
        self.cells[self.exit] = ">"
        self.assertIsNone(self.pick(charge=25))
        self.assertEqual(self.pick(charge=26), "ArrowRight")

    def test_insufficient_forecast_gain_or_absolute_chance(self):
        blocked = tuple(2 if i == self.exit else int(x == "#") for i, x in enumerate(self.cells))
        walks, _ = flower_intercept_board(blocked)
        for old, new in ((.60, .74), (.25, .54)):
            def score(cell, flower, horizon):
                self.assertEqual(horizon, 5)
                return new if cell == self.start + 1 else old

            with patch("agent.flower_intercept_board", return_value=(walks, score)):
                self.assertIsNone(self.pick())

    def test_normal_entry_sends_one_move_only_on_an_unclaimed_route(self):
        def run(remaining=60, chase=None, ok=True):
            nav = DungeonNavigator()
            self.history(walk=nav.reversals, landed=False)
            nav.room_memory.frame = 76
            hud = dict(battery=27, nutrients=5, floor=3, score=15)
            with patch("agent.dungeon_scene", return_value=(self.cells, hud)), \
                    patch.object(nav.chase, "decide", return_value=chase):
                action = nav.step(picture(80, remaining=remaining, ok=ok))
            return action.params.get("key"), nav

        key, nav = run()
        self.assertEqual(key, "ArrowRight")
        self.assertIsNone(nav.corridor)
        self.assertEqual(nav.pending_move[1], self.start + 1)
        self.assertEqual(run(remaining=5)[0], "ArrowUp")
        self.assertEqual(run(chase="ArrowUp")[0], "ArrowUp")
        self.assertEqual(run(ok=False)[0], "ArrowUp")
