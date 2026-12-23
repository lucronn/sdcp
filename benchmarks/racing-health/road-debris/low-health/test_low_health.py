import unittest
from types import SimpleNamespace
from PIL import Image, ImageDraw
from agent import stranded_in_racing_debris


class LowHealthTests(unittest.TestCase):
    def setUp(self):
        self.line = Image.new('L',(256,256))
        ImageDraw.Draw(self.line).line((128,0,128,255), fill=255)
        self.blue = Image.new('L',self.line.size)
        self.blue.putpixel((156,160),255)
        self.obs = SimpleNamespace(frame=80, info={'grid_frames':4}, program=[])

    def eligible(self,x=146,health=2/13):
        return stranded_in_racing_debris(self.blue,(x,200,health),self.line,self.obs)

    def test_health_band_and_pending_steering(self):
        self.assertTrue(self.eligible())
        self.assertFalse(self.eligible(health=2/13+.0001))
        self.assertFalse(self.eligible(x=134))
        self.obs.program=[dict(keys=['ArrowLeft'],start_frame=80,end_frame=83)]
        self.assertFalse(self.eligible())
        self.assertTrue(self.eligible(x=158))

    def test_solid_refill_or_missing_stripe_preserves_the_route(self):
        ImageDraw.Draw(self.blue).rectangle((80,50,87,57),fill=255)
        self.assertFalse(self.eligible())
        self.blue.paste(0,(80,50,88,58))
        self.line.paste(0,(0,0,256,256))
        self.assertFalse(self.eligible())

    def test_car_fill_alone_is_not_debris(self):
        self.blue.paste(0,(0,0,256,256))
        ImageDraw.Draw(self.blue).rectangle((140,195,152,205),fill=255)
        self.assertFalse(self.eligible())
        self.blue.putpixel((121,187),255)
        self.assertTrue(self.eligible())
