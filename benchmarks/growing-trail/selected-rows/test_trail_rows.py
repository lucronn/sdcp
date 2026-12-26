import unittest
from io import BytesIO
from unittest.mock import patch

import numpy as np
from PIL import Image

from growing_trail import Grid, TrailPlayer
from jpeg_rows import covering_intervals


class TrailRows(unittest.TestCase):
    def setUp(self):
        self.rgb = np.full((64, 88, 3), 12, dtype=np.uint8)
        self.grid = Grid(np.array([19, 29, 39, 49]), np.array([18, 28, 38]),
                         (9, 8, 58, 48), np.array([215]*3), np.array([12]*3), (64, 88))
        self.rgb[self.grid.border_points] = 215
        self.rgb[28, [19, 29, 39]] = (2, 197, 32)
        self.rgb[38, 49] = (222, 3, 3)

    def packed_rows(self, jpeg, width, height, reduction, intervals):
        self.assertEqual((width, height, reduction), (88, 64, 1))
        return Image.fromarray(np.concatenate([self.rgb[a:b] for a, b in intervals]))

    def test_partial_pixels_and_border_order(self):
        with patch("growing_trail.read_bands", self.packed_rows):
            centers = self.grid.selected_centers(b"picture")
            np.testing.assert_array_equal(centers, self.rgb[self.grid.ys[:, None], self.grid.xs])
            self.assertEqual(self.grid.read_centers(centers), self.grid.read(self.rgb))
            for y, x in zip(*self.grid.border_points):
                self.rgb[y, x] = 12
                self.assertIsNone(self.grid.selected_centers(b"picture"))
                self.rgb[y, x] = 215

    def test_unsupported_reader_falls_back_on_same_picture(self):
        out = BytesIO()
        Image.fromarray(self.rgb).save(out, "PNG")
        player = TrailPlayer(("r","d","l","u"), False)
        player.grid = self.grid
        with patch("growing_trail.read_bands", return_value=None):
            player.observe_picture(out.getvalue(), self.fail, .2)
        self.assertEqual((player.body, player.food), self.grid.read(self.rgb))

    def test_ambiguous_partial_read_clears_motion(self):
        self.rgb[18, 19] = (222, 3, 3)
        player = TrailPlayer(("r","d","l","u"), True)
        player.grid = self.grid
        player.head = (1, 1)
        with patch("growing_trail.read_bands", self.packed_rows):
            player.observe_picture(b"no full image required", self.fail, .2)
        self.assertIsNone(player.head)
        self.assertIsNone(player.body)

    def test_many_rows_preserve_every_requested_coordinate(self):
        rows = list(range(1, 201, 3)) + [254, 384]
        ranges = covering_intervals(rows)
        covered = {y for a, b in ranges for y in range(a, b)}
        self.assertEqual(len(ranges), 32)
        self.assertTrue(set(rows) <= covered)
        self.assertFalse({253, 383} & covered)
