"""Regression cases for eligibility and cancellation with the frozen participant imported."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

runtime, official = [Path(p).resolve() for p in sys.argv[1:3]]
sys.path[:0] = [str(runtime), str(official)]
import agent

HERE = Path(__file__).resolve().parent
assert (
    sha256((runtime / "agent.py").read_bytes()).hexdigest()
    == json.loads((HERE / "identity.json").read_bytes())["candidate_agent"]
)


class StairTests(unittest.TestCase):
    def setUp(self):
        self.cells = ["#"] * 600
        self.start, self.mid, self.exit = 309, 310, 311
        self.cells[self.start], self.cells[self.mid], self.cells[self.exit] = (
            "@",
            ".",
            ">",
        )
        self.obs = SimpleNamespace(
            frame=100,
            info=dict(width=1600, height=1000, fps=20, grid_frames=4, remaining_s=55),
        )

    def pair(self, charge=18, **kw):
        return agent.dungeon_stair_pair(
            self.obs, self.cells, (3, self.start, 4, charge), "ArrowRight", 5, **kw
        )

    def test_early_exit_keeps_positive_charge(self):
        self.assertIsNotNone(self.pair(3))
        self.assertIsNone(self.pair(2))
        self.assertIsNone(self.pair(18, reserve=True))

    def test_retry_keeps_the_battery_route(self):
        for i in (280, 250):
            self.cells[i] = "."
        self.cells[220] = "b"
        self.assertIsNotNone(self.pair(18, charge_route=True))
        self.assertIsNone(self.pair(18, charge_route=False))

    def test_a_close_flower_behind_a_wall_cannot_reach_the_player(self):
        self.cells[250] = "f"
        self.assertIsNotNone(self.pair())
        self.cells[280] = "."
        self.assertIsNone(self.pair())

    def test_unmet_reserve_rechecks_the_rescue_radius(self):
        for i in range(1, 7):
            self.cells[self.mid - 30 * i] = "."
        self.cells[self.mid - 210] = "f"
        self.assertIsNotNone(self.pair(30, charge_route=False, reserve=20))
        self.assertIsNone(self.pair(30, charge_route=False, reserve=30))

    def test_the_second_arrow_requires_the_unchanged_picture_and_receipt(self):
        hud = dict(floor=3, nutrients=4, battery=18, score=12)
        for mode in ("timely", "late", "changed"):
            with self.subTest(mode=mode):
                nav = agent.DungeonNavigator()
                nav.corridor = self.pair()
                receipt = dict(
                    tool="press_key",
                    ok=True,
                    frame=104,
                    run_frame=101,
                    received_frame=102,
                )
                visible = self.cells.copy()
                if mode == "late":
                    receipt["received_frame"] = 105
                if mode == "changed":
                    visible[280] = "."
                next_obs = SimpleNamespace(
                    frame=104, info=self.obs.info, last_action=receipt
                )
                self.assertEqual(
                    nav.stair_action(next_obs, visible, hud),
                    "ArrowRight" if mode == "timely" else "skip",
                )


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
