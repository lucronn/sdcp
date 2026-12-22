import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw
import agent


class ReturnFromRefillTests(unittest.TestCase):
    def setUp(self):
        self.state = agent.RaceScroll()
        self.line = Image.new('L', (256,256))
        ImageDraw.Draw(self.line).rectangle((127,0,129,255),fill=255)

    def colors(self, boxes=()):
        pickups = Image.new('L',self.line.size)
        draw = ImageDraw.Draw(pickups)
        for b in boxes:
            draw.rectangle(b,fill=255)
        return SimpleNamespace(pickups=pickups,line=self.line)

    def confirm(self):
        old = self.colors([(75,114,82,121)])
        self.state.return_pickups(old,(104,142,.54),348,4,6)
        new = self.colors([(76,134,83,141),(127,100,133,107),(180,120,187,127)])
        return new,self.state.return_pickups(new,(86,147,.74),352,4,6)

    def test_observed_collection_keeps_stripe_pickup_and_clears_on_return(self):
        src, out=self.confirm()
        self.assertEqual(self.state.return_until,362)
        self.assertFalse(out.getpixel((78,136)))
        self.assertTrue(out.getpixel((128,101)))
        self.assertTrue(src.pickups.getpixel((181,121)))
        self.assertIs(self.state.return_pickups(src,(122,150,.74),356,4,6),src.pickups)
        self.assertIsNone(self.state.return_until)

    def test_expires_and_requires_unbroken_control_clock(self):
        src,_=self.confirm()
        for f in (356,360):
            self.assertIsNot(self.state.return_pickups(src,(90,150,.73),f,4,6),src.pickups)
        self.assertIs(self.state.return_pickups(src,(90,150,.73),364,4,6),src.pickups)
        self.confirm()
        self.assertIs(self.state.return_pickups(src,(90,150,.73),360,4,6),src.pickups)

    def test_new_fill_without_a_crossed_square_keeps_other_targets(self):
        for box in ((180,114,187,121),(75,116,77,118),(98,134,110,150)):
            with self.subTest(box=box):
                self.state.reset()
                first=self.colors([box])
                self.state.return_pickups(first,(104,142,.54),100,4,6)
                src=self.colors([(76,134,83,141)])
                self.assertIs(self.state.return_pickups(src,(86,147,.74),104,4,6),src.pickups)

    def test_flat_health_and_missing_car_or_stripe_restore_normal_routing(self):
        src,_=self.confirm()
        self.state.return_pickups(src,None,356,4,6)
        self.assertIsNone(self.state.return_until)
        self.state.reset()
        self.state.return_pickups(self.colors([(75,114,82,121)]),(104,142,.54),100,4,6)
        self.assertIs(self.state.return_pickups(src,(86,147,.54),104,4,6),src.pickups)
        self.confirm()
        src.line=Image.new('L',(256,256))
        self.assertIs(self.state.return_pickups(src,(90,150,.73),356,4,6),src.pickups)
