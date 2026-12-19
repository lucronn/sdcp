"""Exercise the approach rule on the original floor-50 game picture."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
runtime,official,photo = (Path(arg).resolve() for arg in sys.argv[1:4])
sys.path[:0] = [str(runtime),str(official)]
import agent

class ApproachTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ids = json.loads((HERE/"identity.json").read_bytes())
        assert sha256((runtime/"agent.py").read_bytes()).hexdigest() == ids["candidate_agent"]
        cells,hud = agent.dungeon_scene(photo.read_bytes(),agent.DungeonReadings())
        assert (hud["floor"],hud["battery"],cells.index("@")) == (50,9,247)
        cls.cells = cells
        cls.charge = hud["battery"]

    def choose(self, proposed="ArrowDown", *, change=None, remaining=None):
        cells = list(self.cells)
        if change:
            cell,tile=change
            self.assertEqual(cells[cell], ".")
            cells[cell]=tile
        player,stairs=cells.index("@"),cells.index(">")
        walls=tuple(c=="#" for c in cells)
        batteries=tuple(cell for cell,tile in enumerate(cells) if tile=="b")
        reserve,first,_=agent.dungeon_charge_plan(walls,batteries,player,stairs,self.charge)
        return agent.equal_flower_approach(cells,walls,batteries,player,stairs,self.charge,
                                           reserve if remaining is None else remaining,first,proposed)

    def test_preserve_two_extra_charge_on_the_original_board(self):
        self.assertIsNone(agent.rescue_flower(self.cells,247,self.cells.index(">"),9,{},minimum_chance=.55))
        self.assertEqual(self.choose(), "ArrowRight")

    def test_keep_the_existing_best_approach(self):
        self.assertEqual(self.choose("ArrowRight"), "ArrowRight")

    def test_do_not_change_a_step_if_one_flower_is_farther(self):
        self.assertEqual(self.choose(change=(337,"f")), "ArrowDown")

    def test_adjacent_resources_keep_the_existing_choice(self):
        for tile in ("b","f"):
            with self.subTest(tile=tile):
                self.assertEqual(self.choose(change=(248,tile)), "ArrowDown")

    def test_no_viable_exit_keeps_the_proposal(self):
        self.assertEqual(self.choose(remaining=0), "ArrowDown")

    def test_no_chase_has_no_new_move(self):
        self.assertIsNone(self.choose(None))


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]])
