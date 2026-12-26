from types import SimpleNamespace
import unittest
from PIL import Image,ImageDraw

from agent import component_boxes
from flap_flight import FlapFlight, read_flight


class CourtAndOpeningTests(unittest.TestCase):
    def test_short_lower_rim_is_not_the_bird_at_the_same_x(self):
        image=Image.new("RGB",(320,240),"white")
        d=ImageDraw.Draw(image)
        d.rectangle((80,0,239,239),fill="skyblue")
        d.rectangle((111,0,129,141),fill="green")
        d.rectangle((111,215,129,239),fill="green")
        d.ellipse((114,169,129,184),fill="gold")
        x,y,*_=read_flight(image,component_boxes,42)
        self.assertAlmostEqual(y,177,delta=2)

    def test_paired_rims_end_at_court_before_page_margin(self):
        image=Image.new("RGB",(320,260),"white")
        d=ImageDraw.Draw(image)
        d.rectangle((80,18,239,233),fill="skyblue")
        d.rectangle((182,18,201,106),fill="green")
        d.rectangle((182,160,201,233),fill="green")
        d.ellipse((114,119,129,134),fill="gold")
        x,y,bw,bh,height,gates=read_flight(image,component_boxes)
        self.assertLess(height,225)
        self.assertEqual([g[2:] for g in gates],[(89,142)])

    def test_try_a_documented_flap_once_on_an_opening_panel(self):
        image=Image.new("RGB",(320,240),"white")
        d=ImageDraw.Draw(image)
        d.rectangle((70,0,249,239),fill="skyblue")
        d.rectangle((92,92,227,143),fill="darkslategray")
        obs=SimpleNamespace(image=b"opening",elapsed_s=.2,info={"width":800,"height":600})
        player=FlapFlight("Space","press space to flap.")
        read=lambda *_:image
        locate=lambda *_:None
        self.assertEqual(player.decide(obs,read,component_boxes,locate),("press_key",{"key":"Space"}))
        obs.elapsed_s=.4
        self.assertEqual(player.decide(obs,read,component_boxes,locate),("skip",{}))

    def test_a_lost_flyer_cannot_reopen_the_start_panel_during_play(self):
        live=Image.new("RGB",(320,240),"white")
        d=ImageDraw.Draw(live)
        d.rectangle((70,0,249,239),fill="skyblue")
        d.rectangle((174,0,195,78),fill="green")
        d.rectangle((174,150,195,239),fill="green")
        d.ellipse((96,108,111,123),fill="gold")
        panel=Image.new("RGB",(320,240),"white")
        d=ImageDraw.Draw(panel)
        d.rectangle((70,0,249,239),fill="skyblue")
        d.rectangle((92,92,227,143),fill="darkslategray")
        obs=SimpleNamespace(image=b"field",elapsed_s=.2,info={"width":800,"height":600})
        player=FlapFlight("Space","press space to flap.")
        pictures={b"field":live,b"overlap":panel}
        read=lambda data,width:pictures[data]
        player.decide(obs,read,component_boxes,lambda *_:None)
        obs.elapsed_s=.4
        obs.image=b"overlap"
        self.assertEqual(player.decide(obs,read,component_boxes,lambda *_:None),("skip",{}))
