"""Regression coverage for aligned, padded and adjacent rows of camera pixels."""

import random
import unittest

from PIL import Image

from agent import solid_contact_pixels


def render(rows):
    height, width = len(rows), len(rows[0])
    mask = Image.new("1", (width, height))
    mask.putdata([value for row in rows for value in row])
    return mask


def reference(rows):
    height, width = len(rows), len(rows[0])
    out = [[0] * width for _ in rows]
    for y in range(height - 2):
        for x in range(width - 2):
            if all(rows[yy][xx] for yy in range(y, y + 3) for xx in range(x, x + 3)):
                for yy in range(y, y + 3):
                    out[yy][x : x + 3] = [1, 1, 1]
    return render(out).tobytes()


class SolidContactTests(unittest.TestCase):
    def test_boundary_and_random_pictures_match_independent_pixel_oracle(self):
        rng = random.Random(481)
        for width in (1, 2, 3, 7, 8, 9, 15, 16, 19, 32, 256):
            for height in (1, 2, 3, 5, 9):
                for density in (0, 0.4, 0.85, 1):
                    rows = [
                        [rng.random() < density for _ in range(width)]
                        for _ in range(height)
                    ]
                    image = render(rows)
                    self.assertEqual(
                        solid_contact_pixels(image.tobytes(), width, height),
                        reference(rows),
                    )

    def test_retains_a_small_square_and_removes_thin_neighbors(self):
        rows = [
            [c == "X" for c in row]
            for row in ("XX..XXX", "XX..XXX", "X...XXX", "XXX....", ".......")
        ]
        self.assertEqual(
            solid_contact_pixels(render(rows).tobytes(), 7, 5),
            render(
                [
                    [c == "X" for c in row]
                    for row in ("....XXX", "....XXX", "....XXX", ".......", ".......")
                ]
            ).tobytes(),
        )
