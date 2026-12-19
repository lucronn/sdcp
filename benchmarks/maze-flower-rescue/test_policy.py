"""Check the stationary exit and immediate rewards using the compiled participant."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
runtime, official = (Path(s).resolve() for s in sys.argv[1:])
sys.path[:0] = [str(runtime), str(official)]
import agent

ids = json.loads((HERE / "identity.json").read_bytes())
assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == ids["candidate_agent"]


class RescueTests(unittest.TestCase):
    def choice(self, corridor="@..b..>", charge=3, proposed="ArrowDown", below="."):
        cells = ["#"] * (30 * 20)
        player = 62
        cells[player : player + len(corridor)] = corridor
        cells[player + 30] = below
        stairs = cells.index(">")
        walls = tuple(tile == "#" for tile in cells)
        batteries = tuple(i for i, t in enumerate(cells) if t == "b")
        balance, first, _ = agent.dungeon_charge_plan(
            walls, batteries, player, stairs, charge
        )
        chosen = agent.viable_rescue_step(
            cells, walls, batteries, player, stairs, charge, balance, first, proposed
        )
        return balance, chosen

    def test_forfeiting_an_affordable_exit(self):
        self.assertEqual(self.choice(), (3, "ArrowRight"))

    def test_wall_bump_spends_charge_without_translating(self):
        self.assertEqual(self.choice(proposed="ArrowUp"), (3, "ArrowRight"))

    def test_exit_with_one_charge_keeps_the_existing_gamble(self):
        self.assertEqual(self.choice("@..b....>"), (1, "ArrowDown"))

    def test_positive_exit_after_the_detour(self):
        self.assertEqual(self.choice(charge=5), (5, "ArrowDown"))

    def test_adjacent_reward(self):
        for marker in "bf":
            with self.subTest(marker=marker):
                self.assertEqual(self.choice(below=marker)[1], "ArrowDown")

    def test_existing_route_and_immediate_stairs(self):
        self.assertEqual(self.choice(proposed="ArrowRight"), (3, "ArrowRight"))
        self.assertEqual(
            self.choice("@>b", charge=4, proposed="ArrowRight")[1], "ArrowRight"
        )


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
