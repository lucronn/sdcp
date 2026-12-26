from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image
from agent import component_boxes, round_binding
from flap_flight import FlapFlight


class SharedKeyTests(unittest.TestCase):
    def test_documented_shared_key_starts_a_pictured_flyer_once(self):
        for controls,expected in (("Press Space to start. Press Space to flap.","press_key"),
                                  ("Press Enter to start. Press Space to flap.","skip"),
                                  ("Press Space to flap.","skip")):
            with self.subTest(controls=controls):
                player=FlapFlight("Space",controls,round_binding(controls))
                obs=SimpleNamespace(image=b"a",elapsed_s=.2,info={"width":320,"height":240})
                plane=Image.new("RGB",(320,240),"white")
                with patch("flap_flight.read_flight",return_value=(40,90,14,12,177,[])):
                    act=lambda:player.decide(obs,lambda *_:plane,component_boxes,lambda *_:None)
                    self.assertEqual(act()[0],expected)
                    obs.elapsed_s=.4
                    self.assertEqual(act()[0],"skip")

    def test_gate_in_view_already_establishes_flight(self):
        player=FlapFlight("Space","Press Space to flap.",("Space",True))
        obs=SimpleNamespace(image=b"a",elapsed_s=.2,info={"width":320,"height":240})
        with patch("flap_flight.read_flight",return_value=(40,90,14,12,177,[(80,100,60,132)])):
            result=player.decide(obs,lambda *_:Image.new("RGB",(320,240)),component_boxes,lambda *_:None)
        self.assertEqual(result,("skip",{}))
