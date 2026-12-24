import unittest
from PIL import Image, ImageDraw
from paddle import PaddleStripes, Shape


class StripeTest(unittest.TestCase):
    def scene(self, start, dark=False):
        base, ink = (215,30) if dark else (30,215)
        picture = Image.new("L",(100,80),base)
        d = ImageDraw.Draw(picture)
        d.rectangle((0,0,4,79),fill=ink)
        d.rectangle((start,28,start+19,32),fill=ink)
        return picture

    def test_contact_in_both_polarities(self):
        for dark in (False,True):
            reader = PaddleStripes.learn(self.scene(35,dark),Shape(44.5,30,22,6))
            self.assertIsNotNone(reader)
            self.assertEqual(reader.read(self.scene(5,dark)).x,14.5)

    def test_two_runs_or_absent_stripe(self):
        reference=self.scene(35)
        reader=PaddleStripes.learn(reference,Shape(44.5,30,22,6))
        d=ImageDraw.Draw(reference)
        d.rectangle((65,28,84,32),fill=215)
        self.assertIsNone(reader.read(reference))
        self.assertIsNone(reader.read(self.scene(5).resize((90,75))))
        blank=self.scene(5)
        ImageDraw.Draw(blank).line((4,reader.rows[0],25,reader.rows[0]),fill=30)
        self.assertIsNone(reader.read(blank))
