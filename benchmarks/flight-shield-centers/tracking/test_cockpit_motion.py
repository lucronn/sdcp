import unittest
from concurrent.futures import Future
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

from agent import Agent, cockpit_center


def sprite(x=100, y=45):
    image = Image.new("RGB", (200, 125), "#292c34")
    image.paste("#a83232", (x-2, y-2, x+3, y-1))
    image.paste("#a83232", (x-2, y+2, x+3, y+3))
    image.paste("white", (x-1, y, x+2, y+1))
    return image


class CockpitMotionTests(unittest.TestCase):
    def test_brightness_locates_a_center_between_pixels(self):
        image = sprite()
        self.assertEqual(cockpit_center(image, (100, 45)), (804, 364))
        image.putpixel((99, 45), (115, 115, 115))
        self.assertEqual(cockpit_center(image, (100, 45)), (808, 364))

    def test_missing_a_wing_or_the_bright_center(self):
        for zone in (43, 45, 47):
            image = sprite()
            image.paste("black", (98, zone, 103, zone+1))
            self.assertIsNone(cockpit_center(image, (100, 45)))

    def test_ambiguous_flashes_and_truncated_crops(self):
        image = sprite()
        image.paste("white", (98, 44, 103, 47))
        self.assertIsNone(cockpit_center(image, (100, 45)))
        for cell in ((1, 50), (199, 50), (100, 2), (100, 123)):
            self.assertIsNone(cockpit_center(image, cell))

    def setUp(self):
        self.player = Agent()
        self.obs = SimpleNamespace(
            frames=[(.9, b"earlier"), (.95, b"middle"), (1., b"last")],
            image=b"last", elapsed_s=1.,
            info=dict(width=1600, height=1000, fps=20, grid_frames=4))
        self.previous = (804, 364)
        self.image = sprite()

    def points(self, point=(812, 364), center=(816, 364), size=(1600, 1000)):
        decoded = Future()
        decoded.set_result((self.image, size))
        with patch("agent.previous_sprite", return_value=self.previous):
            return self.player.pointer_positions(self.obs, point, decoded=decoded, cockpit=center)

    def test_fractional_motion_uses_existing_lead_and_all_four_ticks(self):
        self.assertEqual(self.points(), [(838, 364), (844, 364), (850, 364), (856, 364)])
        self.assertEqual(self.points(center=None), [(826, 364), (830, 364), (834, 364), (838, 364)])

    def test_changing_the_camera_or_cadence_keeps_the_original_positions(self):
        baseline = self.points(center=None)
        for key, value in (("fps", 25), ("grid_frames", 3)):
            with patch.dict(self.obs.info, {key:value}):
                self.assertEqual(self.points(), baseline)
        self.assertEqual(self.points(size=(800, 500)), baseline)
        self.obs.frames[1] = (.94, b"offset")
        self.assertEqual(self.points(), baseline)
        self.obs.frames[1] = (.95, b"middle")
        self.obs.image = b"other"
        self.assertEqual(self.points(), baseline)

    def test_single_read_and_outlier_preserve_the_original(self):
        baseline = self.points(center=None)
        self.assertEqual(self.points(center=(840, 364)), baseline)
        self.image = Image.new("RGB", self.image.size, "black")
        self.assertEqual(self.points(), baseline)
        self.obs.frames = self.obs.frames[-1:]
        self.assertEqual(self.points(), [(812, 364)])

    def test_earlier_unmatched_sprite_keeps_a_single_position(self):
        self.previous = None
        self.assertEqual(self.points(), [(812, 364)])
        self.previous = (900, 200)
        self.assertEqual(self.points(), [(812, 364)])

    def test_positions_stop_at_the_edge_of_the_game(self):
        self.previous = (1564, 876)
        self.image = sprite(195, 109)
        self.assertEqual(self.points((1580, 892), (1583, 894)), [(1599, 899)]*4)
