"""Pixel-equivalence tests for the racing score-strip shortcut."""

import random
import unittest
from unittest.mock import patch
from PIL import Image
import agent

STRIP = (10, 8, 64, 24)


def reference(blue):
    if blue.crop(STRIP).getbbox() is None:
        return blue
    marks = agent.solid_racing_marks(blue.crop((5, 3, 69, 29)))
    output = blue.copy()
    output.paste(marks.crop((5, 5, 59, 21)), STRIP)
    return output


class ScoreStripTest(unittest.TestCase):
    def compare(self, image):
        before = image.tobytes()
        expected = reference(image)
        actual = agent.race_pickups_under_score(image)
        self.assertEqual(actual.tobytes(), expected.tobytes())
        self.assertEqual(image.tobytes(), before)
        if expected is image:
            self.assertIs(actual, image)

    def test_every_crossing_edge_position(self):
        image = Image.new("L", (256, 256))
        for x in range(5, 69):
            for y in (3, 5, 7, 8, 20, 22, 24):
                image.paste(255, (x, y, x + 5, y + 5))
                self.compare(image)
                image.paste(0, (x, y, x + 5, y + 5))
        for y in range(3, 29):
            for x in (5, 6, 8, 61, 63, 64):
                image.paste(255, (x, y, x + 5, y + 5))
                self.compare(image)
                image.paste(0, (x, y, x + 5, y + 5))

    def test_empty_digits_and_objects(self):
        image = Image.new("L", (256, 256))
        self.compare(image)
        image.paste(255, (16, 8, 18, 22))
        with patch.object(
            agent, "solid_racing_marks", wraps=agent.solid_racing_marks
        ) as full:
            result = agent.race_pickups_under_score(image)
            self.assertIsNone(result.getbbox())
            full.assert_not_called()
        image.paste(255, (55, 5, 67, 16))
        self.compare(image)
        with patch.object(
            agent, "solid_racing_marks", wraps=agent.solid_racing_marks
        ) as full:
            agent.race_pickups_under_score(image)
            full.assert_called_once()

    def test_varied_gray_levels_sizes_and_dense_patterns(self):
        rng = random.Random(101)
        for size in ((256, 256), (73, 31), (19, 15)):
            image = Image.new("L", size)
            for values in (
                (0, 255),
                (0, 127, 128, 254, 255),
                (251, 252, 253, 254, 255),
            ):
                for _ in range(12):
                    image.paste(
                        Image.frombytes(
                            "L",
                            (64, 26),
                            bytes(rng.choice(values) for _ in range(64 * 26)),
                        ),
                        (5, 3),
                    )
                    self.compare(image)
            for fill in (0, 127, 254, 255):
                self.compare(Image.new("L", size, fill))
