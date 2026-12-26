"""Exercise the normal flight policy on photographed-shape equivalents."""
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw

from agent import component_boxes
from flap_flight import FlapFlight


class LaunchResponseTests(unittest.TestCase):
    def picture(self, bird_y, color=(225, 83, 42), twin=False):
        image = Image.new("RGB", (320,240), "#252831")
        draw = ImageDraw.Draw(image)
        draw.rectangle((50,10,269,220), fill="#508bac")
        draw.ellipse((76,52,105,72), fill="white")
        positions = [137, 114] if twin else [137]
        for x in positions:
            draw.ellipse((x,bird_y,x+13,bird_y+11), fill=color)
        return image

    def opening(self, *, receipt=True, twin=False, stationary=False, color=(225,83,42)):
        player = FlapFlight("Space", "Press Space to start. Press Space to flap.", ("Space",True))
        def turn(frame, y, previous=None, middle=None):
            obs = SimpleNamespace(image=self.picture(y,color,twin), elapsed_s=frame/20,
                                  info={"width":320,"fps":20,"grid_frames":4},
                                  frames=[] if middle is None else [((frame-2)/20,self.picture(middle,color,twin))],
                                  last_action=previous)
            return player.decide(obs,lambda plane,_:plane,component_boxes,lambda *_:None)
        self.assertEqual(turn(4,130), ("press_key",{"key":"Space"}))
        turn(8,130,{"tool":"press_key","ok":receipt,"run_frame":5},130)
        original = player.x
        turn(12,130 if stationary else 112,{"tool":"skip","ok":True},130 if stationary else 119)
        return player,original,turn

    def test_follows_the_unique_rising_patch_across_a_static_brighter_shape(self):
        for color in ((225,83,42),(193,43,218)):
            with self.subTest(color=color):
                player, old, turn = self.opening(color=color)
                self.assertLess(old,55)
                self.assertTrue(player.launch_track.correcting)
                self.assertAlmostEqual(player.x,94,delta=2)
                turn(16,106)
                self.assertAlmostEqual(player.last_y,102,delta=2)
                turn(24,109)
                self.assertIsNone(player.launch_track)
                self.assertIsNone(player.last_y)

    def test_rejection_ambiguity_and_stationary_color_cannot_replace_the_actor(self):
        for kwargs in ({"receipt":False},{"twin":True},{"stationary":True}):
            with self.subTest(**kwargs):
                player,old,_ = self.opening(**kwargs)
                self.assertEqual(player.x,old)
                self.assertFalse(player.launch_track and player.launch_track.correcting)
