import unittest
from PIL import Image, ImageDraw
from agent import reachable_race_refills


class ReachableRefillTests(unittest.TestCase):
    def setUp(self):
        self.line = Image.new('L',(256,256))
        ImageDraw.Draw(self.line).rectangle((127,0,128,255),fill=255)
        self.field = Image.new('L', self.line.size)

    def test_last_reachable_pixel_and_distant_square(self):
        draw = ImageDraw.Draw(self.field)
        draw.rectangle((187,53,194,60),fill=255)
        draw.point((186,56),fill=255)
        selected = reachable_race_refills(self.field,self.line,(128,190,1/13))
        self.assertEqual(selected.getbbox(),(186,56,187,57))
        self.assertEqual(self.field.getpixel((187,56)),255)

    def test_near_current_car_or_stripe(self):
        draw = ImageDraw.Draw(self.field)
        for x in (10,61,96):
            draw.point((x,60),fill=255)
        selected = reachable_race_refills(self.field,self.line,(8,178,0.))
        self.assertEqual([selected.getpixel((x,60)) for x in (10,61,96)],[255,0,255])

    def test_full_tank_and_unknown_stripe(self):
        self.field.paste(255,(230,40,240,48))
        self.assertIs(reachable_race_refills(self.field,self.line,(128,150,1.)),self.field)
        self.assertIs(reachable_race_refills(self.field,Image.new('L',self.line.size),(128,150,0.)),self.field)
