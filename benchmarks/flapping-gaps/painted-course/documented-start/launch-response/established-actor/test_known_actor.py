import unittest
from types import SimpleNamespace

from PIL import Image,ImageDraw
from agent import component_boxes
from flap_flight import FlapFlight


class KnownActorTests(unittest.TestCase):
    def picture(self,y,overlap=False):
        im=Image.new("RGB",(320,240),"#292d31")
        d=ImageDraw.Draw(im)
        d.rectangle((50,10,269,220),fill="#508bac")
        if overlap:
            d.rectangle((135,y-8,192,y+17),fill="white")
        d.ellipse((137,y,150,y+11),fill="#d35d2e")
        return im

    def test_corroborated_actor_can_go_out_of_view_without_silhouette_substitution(self):
        player=FlapFlight("Space","Press Space to start. Press Space to flap.",("Space",True))
        def decide(frame,y,mid,covered,receipt=None):
            obs=SimpleNamespace(image=self.picture(y,covered),elapsed_s=frame/20,
                frames=[((frame-2)/20,self.picture(mid,covered))],last_action=receipt,
                info={"fps":20,"grid_frames":4,"width":320})
            return player.decide(obs,lambda im,_:im,component_boxes,lambda *_:None)
        self.assertEqual(decide(4,130,130,False),("press_key",{"key":"Space"}))
        decide(8,129,130,False,{"ok":True,"tool":"press_key","run_frame":5})
        self.assertIsNotNone(player.last_y)
        decide(12,110,117,True)
        self.assertIsNone(player.launch_track)
        self.assertIsNone(player.last_y)
        decide(16,102,105,False)
        self.assertAlmostEqual(player.last_y,98,delta=2)
