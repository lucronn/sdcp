import unittest
from types import SimpleNamespace
from PIL import Image
import agent


class SideClearanceTest(unittest.TestCase):
    def setUp(self):
        self.mask = Image.new('L', (256, 256))
        self.car = (100, 100, .8)
        self.obs = SimpleNamespace(info={'grid_frames':2}, frame=20, program=[])

    def grazes(self, keys=(2,0), speed=6):
        return agent.grazes_track_side(self.mask,self.car,self.obs,speed,keys)

    def test_both_sides_of_the_clear_body(self):
        for x in (97,115):
            with self.subTest(x=x):
                self.mask.putpixel((x,82),255)
                self.assertTrue(self.grazes())
                self.mask.putpixel((x,82),0)

    def test_contact_anywhere_in_the_window_keeps_the_original_plan(self):
        self.mask.putpixel((115,82),255)
        self.mask.putpixel((106,68),255)
        self.assertFalse(self.grazes())

    def test_no_extra_vertical_or_second_horizontal_pixel(self):
        for xy in ((116,82),(96,82),(106,91)):
            self.mask.putpixel(xy,255)
        self.assertFalse(self.grazes())

    def test_applies_the_queued_keys_before_the_candidate(self):
        self.mask.putpixel((115,82),255)
        self.obs.program=[{'start_frame':20,'end_frame':21,'keys':['ArrowLeft']}]
        self.assertFalse(self.grazes())

    def test_requires_measured_motion_and_a_lateral_plan(self):
        self.mask.putpixel((115,82),255)
        for keys,speed in (((0,3),6),((2,),6),((2,0),0),((2,0),float('nan'))):
            self.assertFalse(self.grazes(keys,speed))
