from types import SimpleNamespace
import unittest

from PIL import Image

from agent import committed_refill_mask


class QueuedPickupTests(unittest.TestCase):
    def setUp(self):
        self.current = Image.new("L",(256,256))
        self.old = self.current.copy()
        self.region = (154,120,161,128)
        self.current.paste(255,self.region)
        self.current.paste(255,(154,205,162,213))
        self.old.paste(255,(154,96,161,104))
        self.previous = (356,4,(134,160,.54),self.old)
        self.player = (146,148,.46)
        self.obs = SimpleNamespace(frame=356,info={"grid_frames":4},last_action={"ok":True},program=[
            {"start_frame":356,"end_frame":357,"keys":["ArrowUp"]},
            {"start_frame":357,"end_frame":358,"keys":["ArrowRight"]},
            {"start_frame":358,"end_frame":360,"keys":["ArrowDown"]}])

    def read(self):
        return committed_refill_mask(self.current,self.previous,self.player,self.obs,6.)

    def test_reached_square_is_removed_only_from_the_future_plan(self):
        expected = self.current.copy()
        expected.paste(0,self.region)
        result = self.read()
        self.assertEqual(result.tobytes(),expected.tobytes())
        self.assertEqual(self.current.getpixel((157,124)),255)
        self.assertEqual(self.old.getpixel((157,100)),255)

    def test_stale_pair_or_incomplete_program_keeps_the_reward(self):
        self.previous=(352,*self.previous[1:])
        self.assertIs(self.read(),self.current)
        self.previous=(356,*self.previous[1:])
        self.obs.program[2]["start_frame"]=359
        self.assertIs(self.read(),self.current)
        self.obs.program[2]["start_frame"]=358
        self.obs.last_action={"ok":False}
        self.assertIs(self.read(),self.current)

    def test_uncertain_path_or_near_miss_keeps_the_reward(self):
        self.obs.program[1]["keys"]=["ArrowLeft"]
        self.assertIs(self.read(),self.current)
        self.obs.program[1]["keys"]=["ArrowRight","ArrowDown"]
        self.assertIs(self.read(),self.current)
        self.obs.program[1]["keys"]=["ArrowRight"]
        self.player=(143,148,.46)
        self.assertIs(self.read(),self.current)

    def test_thin_wrongly_moving_or_car_colored_regions_are_retained(self):
        self.old.paste(0,(154,96,161,104))
        self.old.paste(255,(154,92,161,100))
        self.assertIs(self.read(),self.current)
        self.old.paste(0,(154,92,161,100))
        self.old.paste(255,(154,96,161,104))
        self.current.paste(0,(154,121,161,128))
        self.assertIs(self.read(),self.current)
        self.current.paste(255,self.region)
        self.previous=(356,4,(157,100,.54),self.old)
        self.assertIs(self.read(),self.current)

    def test_two_possible_pickups_and_cropped_border_are_left_intact(self):
        # A second isolated 4-by-4 square also enters the committed footprint.
        self.current.paste(255,(146,123,150,127))
        self.old.paste(255,(146,99,150,103))
        self.assertIs(self.read(),self.current)
        self.current = Image.new("L",(256,256))
        self.current.paste(255,(0,120,6,128))
        self.old = Image.new("L",(256,256))
        self.old.paste(255,(0,96,6,104))
        self.previous=(356,4,(24,160,.54),self.old)
        self.player=(8,148,.46)
        self.assertIs(self.read(),self.current)
