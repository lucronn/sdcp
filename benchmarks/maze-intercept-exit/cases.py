"""Check the actual July picture and protect the decisions surrounding the intercept tie."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
runtime, official, picture = map(Path,sys.argv[1:4])
sys.path[:0]=[str(runtime),str(official)]
import agent


class InterceptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ids=json.loads((HERE/"identity.json").read_bytes())
        assert sha256((runtime/"agent.py").read_bytes()).hexdigest()==ids["candidate_agent"]
        jpeg=picture.read_bytes()
        original=json.loads((HERE/"opportunity.json").read_bytes())
        assert sha256(jpeg).hexdigest()==original["originals"]["7384"]
        cells,hud=agent.dungeon_scene(jpeg,agent.DungeonReadings())
        cls.cells=cells
        cls.charge=hud["battery"]
        cls.player=cells.index("@")
        cls.stairs=cells.index(">")
        blocked=tuple(2 if i==cls.stairs else int(c=="#") for i,c in enumerate(cells))
        walks,score=agent.flower_intercept_board(blocked)
        cls.steps=walks[cls.player]
        cls.score=staticmethod(score)
        down=next(target for target,key in cls.steps if key=="ArrowDown")
        cls.best=score(down,401,cls.charge)

    def rescue(self, cells=None, **overrides):
        kwargs=dict(minimum_chance=0.,price_after_pickup=True)
        kwargs.update(overrides)
        return agent.rescue_flower(cells or self.cells,self.player,self.stairs,self.charge,{},**kwargs)

    def tie(self, cells=None, flower=401, score=None):
        return agent.tied_intercept_exit(cells or self.cells,self.player,self.stairs,self.charge,flower,
                                         self.steps,score or self.score,self.best,"ArrowDown")

    def test_real_tie_favors_the_stronger_conditional_exit(self):
        self.assertEqual(self.rescue(),"ArrowRight")

    def test_ordinary_rescue_without_the_tie_option(self):
        self.assertEqual(self.rescue(price_after_pickup=False),"ArrowDown")

    def test_less_likely_move_cannot_buy_an_exit(self):
        def lower(dest,flower,horizon):
            return self.score(dest,flower,horizon) - (.000001 if dest==370 else 0)
        self.assertEqual(self.tie(score=lower),"ArrowDown")

    def test_uncatchable_next_square_cannot_price_a_pickup(self):
        self.assertEqual(self.tie(flower=493,score=lambda *args:self.best),"ArrowDown")

    def test_an_adjacent_resource_takes_priority(self):
        for marker in ("b","f",">"):
            grid=list(self.cells)
            grid[368]=marker
            with self.subTest(marker=marker):
                self.assertEqual(self.tie(cells=grid),"ArrowDown")

    def test_multiple_local_flowers_use_the_ordinary_rescue(self):
        grid=list(self.cells)
        grid[398]="f"
        parent=self.rescue(grid,price_after_pickup=False)
        with patch.object(agent,"tied_intercept_exit",side_effect=AssertionError("unexpected tie-break")):
            self.assertEqual(self.rescue(grid),parent)

    def test_equal_or_unusable_conditional_exit_keeps_the_original(self):
        for reserve in (-1,0,5):
            with self.subTest(reserve=reserve),patch.object(agent,"dungeon_charge_plan",return_value=(reserve,None,None)):
                self.assertEqual(self.tie(),"ArrowDown")

    def test_threshold_and_longer_horizon_keep_the_previous_choice(self):
        self.assertIsNone(self.rescue(minimum_chance=.9))
        with patch.object(agent,"tied_intercept_exit",side_effect=AssertionError("outside short horizon")):
            for charge in (1,4):
                a=agent.rescue_flower(self.cells,self.player,self.stairs,charge,{},price_after_pickup=True)
                b=agent.rescue_flower(self.cells,self.player,self.stairs,charge,{})
                self.assertEqual(a,b)


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]])
