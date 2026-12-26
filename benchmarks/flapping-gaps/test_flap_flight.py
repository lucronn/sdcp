import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw

from agent import component_boxes
from flap_flight import FlapFlight, flap_key, read_flight


class FlapTests(unittest.TestCase):
    goal="fly through the gaps."

    def test_requires_an_impulse_binding_and_a_gap_goal(self):
        cases=(("press space to flap.",self.goal,"Space"),
               ("press space or arrow up to flap.",self.goal,"Space"),
               ("tap up arrow to flap.",self.goal,"ArrowUp"),
               ("hold space to rise.",self.goal,None),
               ("never press space to flap.",self.goal,None),
               ("press space to flap.","collect painted flags",None))
        for controls,goal,key in cases:
            with self.subTest(controls=controls,goal=goal):
                self.assertEqual(flap_key(controls,goal),key)

    def test_rims_survive_overlapping_hud_and_crossing_flyer(self):
        img=Image.new("RGB",(320,240),"white")
        draw=ImageDraw.Draw(img)
        draw.rectangle((80,0,239,239),fill="skyblue")
        draw.rectangle((116,0,134,99),fill="green")
        draw.rectangle((116,160,134,239),fill="green")
        draw.rectangle((110,13,143,17),fill="black")
        draw.ellipse((114,118,129,133),fill="gold")
        x,y,bw,bh,h,gates=read_flight(img,component_boxes)
        self.assertAlmostEqual(x,42,delta=2)
        self.assertAlmostEqual(y,126,delta=2)
        self.assertEqual((bh,h),(16,240))
        self.assertEqual(len(gates),1)
        self.assertEqual(gates[0][2:],(100,160))

    def test_retry_needs_pictured_terminal_state_and_is_sent_once(self):
        controller=FlapFlight("Space","press r to restart.")
        blank=Image.new("RGB",(320,240),"white")
        obs=SimpleNamespace(image=b"terminal",elapsed_s=.2,info={"width":800,"height":600})
        def step(word):
            return controller.decide(obs,lambda *_:blank,component_boxes,
                                     lambda image,text:(.5,.5) if text==word else None)
        self.assertEqual(step("game over!"),("skip",{}))
        obs.elapsed_s=.8
        self.assertEqual(step("game over!"),("press_key",{"key":"r"}))
        obs.elapsed_s=2.
        self.assertEqual(step("game over!"),("skip",{}))
        obs.image=b"unknown"
        self.assertEqual(step(""),("skip",{}))
        obs.elapsed_s=3.
        self.assertEqual(step(""),("skip",{}))
