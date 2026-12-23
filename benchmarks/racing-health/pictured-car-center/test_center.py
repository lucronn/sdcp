import unittest
from PIL import Image, ImageDraw
from agent import pictured_car_y, track_player


class PicturedCarCenterTests(unittest.TestCase):
    def field(self, lo=164, hi=179):
        ink = Image.new('L',(256,256))
        ImageDraw.Draw(ink).rectangle((120,lo,135,hi),fill=255)
        return ink

    def test_two_missing_pixels_do_not_shift_center_or_health(self):
        ink = self.field()
        filled = self.field(177,179)
        ink.putpixel((126,176),0)
        ink.putpixel((127,176),0)
        self.assertEqual(pictured_car_y(ink,128,171),172)
        self.assertEqual(track_player(ink,filled),(128,172,2/13))

    def test_clipped_split_short_and_overlapping_edges_keep_the_estimate(self):
        for field, guess in [(self.field(240,255),247),(self.field(164,178),170),(self.field(164,181),171)]:
            self.assertEqual(pictured_car_y(field,128,guess),guess)
        touching=self.field(128,143)
        self.assertEqual(track_player(touching,Image.new('L',touching.size))[1],134)
        split=self.field()
        ImageDraw.Draw(split).line((126,173,130,173),fill=0)
        split.putpixel((127,162),255)
        self.assertEqual(pictured_car_y(split,128,171),171)

    def test_evidence_at_a_different_position(self):
        mask=Image.new('L',(64,64))
        ImageDraw.Draw(mask).rectangle((18,31,33,46),fill=255)
        self.assertEqual(pictured_car_y(mask,26,40),39)
