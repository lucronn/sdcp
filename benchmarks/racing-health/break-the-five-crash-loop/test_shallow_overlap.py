"""Exercise both sides of the measured overlap and keep existing edge behavior."""

import unittest
from types import SimpleNamespace
from PIL import Image
from agent import separate_descending_car


class ShallowEdgeTests(unittest.TestCase):
    def move(self, marks, fill=0.25, fringe=None, speed=6):
        mask = Image.new("L", (256, 256)) if fringe is None else fringe
        for box in marks:
            mask.paste(255, box)
        obs = SimpleNamespace(frame=4, info={"grid_frames": 4}, program=[])
        return tuple(
            separate_descending_car([4] * 4, marks, mask, (86, 153, fill), obs, speed)
        )

    def test_mirrored_shallow_overlap(self):
        self.assertEqual(self.move([(67, 112, 81, 126)]), (2, 4, 4, 4))
        self.assertEqual(self.move([(91, 112, 105, 126)]), (1, 4, 4, 4))
        self.assertEqual(self.move([(67, 112, 79, 126)], fill=0.8), (2, 4, 4, 4))

    def test_health_depth_and_path_checks(self):
        for marks, fill in (
            ([(67, 112, 81, 126)], 0.51),
            ([(67, 112, 86, 126)], 0.25),
            ([(67, 112, 81, 126), (91, 112, 105, 126)], 0.25),
        ):
            self.assertEqual(self.move(marks, fill=fill), (4, 4, 4, 4))
        fringe = Image.new("L", (256, 256))
        fringe.putpixel((92, 123), 255)
        self.assertEqual(self.move([(67, 112, 81, 126)], fringe=fringe), (4, 4, 4, 4))
        self.assertEqual(self.move([(67, 112, 81, 126)], speed=7), (4, 4, 4, 4))
