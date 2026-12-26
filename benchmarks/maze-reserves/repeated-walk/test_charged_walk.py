import unittest
from types import SimpleNamespace

from agent import DungeonReversals


class ChargedWalkTests(unittest.TestCase):
    def setUp(self):
        self.walk = DungeonReversals()
        self.board = list("#..@...>".ljust(600, "#"))

    def observe(self, frame, pos, charge, *, food=4, **changes):
        receipt = dict(frame=frame, run_frame=frame-2, received_frame=frame-2, tool="press_key", ok=True)
        receipt.update(changes)
        obs = SimpleNamespace(frame=frame, info=dict(fps=20, grid_frames=4), last_action=receipt)
        self.walk.observe_camera(obs, 3, 7, food, charge, pos)

    def cycle(self):
        for i, pos in enumerate((2, 3, 2, 3)):
            self.observe(4*(i+1), pos, 40-i)

    def alternate(self, key="ArrowLeft"):
        return self.walk.diversion(self.board, 3, 7, 37, key)

    def test_one_diversion_only_on_a_proposed_return(self):
        self.cycle()
        self.assertEqual(self.alternate(), "ArrowRight")
        self.assertIsNone(self.alternate("ArrowRight"))
        self.observe(20, 4, 36)
        self.assertIsNone(self.walk.diversion(self.board, 4, 7, 36, "ArrowLeft"))

    def test_adjacent_collectibles_and_unreachable_exit(self):
        self.cycle()
        for cell in ("f","b"):
            self.board[2] = cell
            self.assertIsNone(self.alternate())
        self.board[2] = "."
        self.board[4] = "#"
        self.assertIsNone(self.alternate())

    def test_unchanged_picture_is_not_another_landing(self):
        for frame, pos, charge in ((4,2,40),(8,3,39),(12,3,39),(16,2,38),(20,2,38)):
            self.observe(frame,pos,charge)
        self.assertIsNone(self.alternate())
        self.observe(24,3,37)
        self.assertEqual(self.alternate(), "ArrowRight")

    def test_missing_or_refused_observations_break_the_history(self):
        for frame, kwargs in ((24,{}),(20,dict(ok=False)),(20,dict(run_frame=14)),
                              (20,dict(replaced=True)),(20,dict(food=5))):
            self.walk.clear()
            self.cycle()
            self.observe(frame,3,37,**kwargs)
            self.assertIsNone(self.alternate())

    def test_low_charge_does_not_inherit_a_high_charge_cycle(self):
        for i,pos in enumerate((2,3,2,3)):
            self.observe(4*(i+1),pos,28-i)
        self.observe(20,2,24)
        self.assertFalse(self.walk.recovering)
        self.assertIsNone(self.walk.high_frame)
