import unittest
from types import SimpleNamespace

from agent import pictured_battery_step


class VisibleChargeTest(unittest.TestCase):
    def setUp(self):
        self.player = 308
        self.cells = list("#" * 600)
        self.cells[303:320] = "." * 17
        self.cells[308], self.cells[309], self.cells[315] = "@", "b", ">"
        self.obs = SimpleNamespace(
            frame=100, elapsed_s=5.0,
            info=dict(width=1600, height=1000, fps=20, grid_frames=4),
            last_action=dict(ok=True, tool="skip", frame=100, run_frame=97),
        )
        self.hud = dict(floor=3, nutrients=2, score=6, battery=1)

    def choose(self, proposed="ArrowLeft", hint=None):
        return pictured_battery_step(self.obs, self.cells, self.hud, self.player, proposed, hint)

    def test_last_point(self):
        self.assertEqual(self.choose(), "ArrowRight")

    def test_stationary_route_recommends_this_supply(self):
        self.hud["battery"] = 10
        self.assertEqual(self.choose(hint="ArrowRight"), "ArrowRight")
        self.assertIsNone(self.choose())
        self.assertIsNone(self.choose(hint="ArrowUp"))

    def test_keep_productive_or_blocked_original_move(self):
        for terrain in ("f", ">", "b", "#"):
            self.cells[307] = terrain
            self.cells[315] = "." if terrain == ">" else ">"
            self.assertIsNone(self.choose(), terrain)

    def test_competing_supplies_require_a_route(self):
        self.cells[338] = "b"
        self.assertIsNone(self.choose())
        self.assertEqual(self.choose(hint="ArrowDown"), "ArrowDown")

    def test_wrong_frame_or_error(self):
        for key, value in (("ok", False), ("error", "dropped"), ("run_frame", 96),
                           ("frame", 96), ("replaced", True), ("tool", "other")):
            with self.subTest(key=key):
                original = self.obs.last_action.copy()
                self.obs.last_action[key] = value
                self.assertIsNone(self.choose())
                self.obs.last_action = original

    def test_mismatched_clock_or_viewport(self):
        for key in ("width", "height", "fps", "grid_frames"):
            value = self.obs.info[key]
            self.obs.info[key] = value + 1
            self.assertIsNone(self.choose())
            self.obs.info[key] = value
        self.obs.elapsed_s = 5.4
        self.assertIsNone(self.choose())

    def test_unreadable_hud_or_board(self):
        self.hud["score"] = 5
        self.assertIsNone(self.choose())
        self.hud["score"] = 6
        self.cells[313] = "?"
        self.assertIsNone(self.choose())
        self.cells[313] = "@"
        self.assertIsNone(self.choose())

    def test_row_edge_is_not_adjacent(self):
        self.cells = list("." * 600)
        self.player = 329
        self.cells[329], self.cells[330], self.cells[340] = "@", "b", ">"
        self.assertIsNone(self.choose())
