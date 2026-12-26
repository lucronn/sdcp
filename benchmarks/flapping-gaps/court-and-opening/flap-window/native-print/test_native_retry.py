import unittest
from types import SimpleNamespace

from PIL import Image
from flap_flight import FlapFlight


class StationaryRetryTests(unittest.TestCase):
    def test_rereads_stationary_label_at_source_size_once(self):
        widths = []
        def locate(image, word):
            widths.append(image.width)
            if image.width == 840 and word == "game over!":
                return (.5, .5)
        def thumbnail(_, width):
            return Image.new("RGB", (width, 240), "white")
        game = FlapFlight("Space", "Press R to restart after game over.")
        obs = SimpleNamespace(image=b"frozen", elapsed_s=.2, info={"width":840,"height":620})
        def decide(t):
            obs.elapsed_s = t
            return game.decide(obs, thumbnail, lambda _: [], locate)
        self.assertEqual(decide(.2), ("skip", {}))
        self.assertEqual(widths, [])
        self.assertEqual(decide(.6), ("press_key", {"key":"r"}))
        self.assertEqual(widths, [800, 800, 840])
        self.assertEqual(decide(1.), ("skip", {}))
        self.assertEqual(widths, [800, 800, 840])

    def test_no_documented_retry_leaves_native_reads_unused(self):
        def thumbnail(_, width):
            self.assertLessEqual(width,800)
            return Image.new("RGB", (width, 200), "white")
        game = FlapFlight("Space", "Press Space to flap.")
        obs = SimpleNamespace(image=b"frozen", elapsed_s=.2, info={"width":920, "height":700})
        for t in (.2, .8):
            obs.elapsed_s = t
            self.assertEqual(game.decide(obs, thumbnail, lambda _: [], lambda *_: None), ("skip", {}))
