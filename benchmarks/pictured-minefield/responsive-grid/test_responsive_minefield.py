import unittest

import numpy as np
from PIL import Image, ImageDraw

from minefield import bevel_direction, opening_grid


def pictured_grid(missing=False):
    image = Image.new("L", (530, 390), 215)
    pen = ImageDraw.Draw(image)
    for row in range(7):
        for col in range(10):
            if missing and (row, col) == (3, 0):
                continue
            x, y = 17 + col * 48, 20 + row * 48
            pen.rectangle((x, y, x + 47, y + 47), fill=215)
            pen.polygon(
                [
                    (x, y),
                    (x + 47, y),
                    (x + 42, y + 4),
                    (x + 4, y + 4),
                    (x + 4, y + 42),
                    (x, y + 47),
                ],
                fill=246,
            )
            pen.polygon(
                [
                    (x, y + 47),
                    (x + 47, y + 47),
                    (x + 47, y),
                    (x + 43, y + 4),
                    (x + 43, y + 43),
                    (x + 4, y + 43),
                ],
                fill=183,
            )
    return image


class ResponsiveMinefield(unittest.TestCase):
    def test_blurred_outer_fences_and_fractional_tile_pitch(self):
        image = pictured_grid()
        for size in ((398, 292), (415, 305), (530, 390)):
            with self.subTest(size=size):
                subject = np.asarray(
                    image.resize(size, Image.Resampling.BILINEAR), dtype=np.int16
                )
                grid = opening_grid(subject)
                self.assertIsNotNone(grid)
                self.assertEqual((len(grid.xs), len(grid.ys)), (11, 8))
                for col in range(10):
                    self.assertAlmostEqual(
                        grid.center(3, col)["x"],
                        (17 + (col + 0.5) * 48) * size[0] / 530,
                        delta=2,
                    )

    def test_one_missing_outer_tile_cannot_confirm_the_opening(self):
        image = pictured_grid(missing=True).resize(
            (398, 292), Image.Resampling.BILINEAR
        )
        self.assertIsNone(opening_grid(np.asarray(image, dtype=np.int16)))

    def test_flat_image_has_no_grid(self):
        self.assertIsNone(opening_grid(np.full((292, 398), 215, dtype=np.int16)))

    def test_both_visible_bevels_can_reach_the_picture_boundary(self):
        for left, right, expected in ((246, 182, 1), (182, 246, -1)):
            profile = np.full(45, 220, dtype=np.int16)
            profile[:3], profile[35:38] = left, right
            self.assertEqual(bevel_direction(profile, 17, 8, 26, 220), expected)

    def test_one_visible_pixel_is_not_a_second_bevel(self):
        profile = np.full(45, 220, dtype=np.int16)
        profile[0], profile[35:38] = 246, 182
        self.assertEqual(bevel_direction(profile, 17, 8, 26, 220), 0)
