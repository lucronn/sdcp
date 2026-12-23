"""The replacement uses pictured edges after the accepted program and checks its destination."""
import unittest
from types import SimpleNamespace

from PIL import Image
from agent import separate_descending_car


class DescendingCarTests(unittest.TestCase):
    def steer(self, *, x=134, y=160, speed=6, marks=((114,138,127,151),), moves=(4,4,4,4), program=(), extra=None):
        image = Image.new("L", (256,256))
        if extra:
            image.putpixel(extra,255)
        obs = SimpleNamespace(frame=20,program=program,info={"grid_frames":4})
        return tuple(separate_descending_car(moves,marks,image,(x,y,.6),obs,speed))

    def test_one_outward_tick_then_three_down(self):
        self.assertEqual(self.steer(),(2,4,4,4))
        self.assertEqual(self.steer(x=121,marks=((128,138,141,151),)),(1,4,4,4))

    def test_committed_motion_changes_the_starting_position(self):
        program=[dict(keys=["ArrowLeft"],start_frame=20,end_frame=21),dict(keys=["ArrowDown"],start_frame=21,end_frame=24)]
        self.assertEqual(self.steer(x=140,y=142,program=program),(2,4,4,4))
        self.assertEqual(self.steer(x=140,y=142),(4,4,4,4))

    def test_partial_descent_different_speed_and_a_far_edge_preserve_the_plan(self):
        for args in (dict(moves=(4,3,4,4)),dict(speed=7.5),dict(x=138),dict(y=245),dict(marks=())):
            with self.subTest(args=args):
                self.assertEqual(self.steer(**args),args.get("moves",(4,4,4,4)))

    def test_ambiguous_edge_and_occupied_replacement(self):
        near=(114,138,127,151)
        for args in (dict(marks=(near,(142,135,153,147))),dict(marks=(near,(137,120,143,128))),dict(extra=(143,135))):
            with self.subTest(args=args):
                self.assertEqual(self.steer(**args),(4,4,4,4))
