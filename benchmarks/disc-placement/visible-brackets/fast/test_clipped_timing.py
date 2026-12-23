import unittest

import numpy as np
from clipped_board import channel_mean, colorful, field_bounds, read_visible
from test_clipped_board import board_picture


class SharedBoardPlanesTests(unittest.TestCase):
    def test_thresholds_and_mean_match_old_reductions(self):
        rng = np.random.default_rng(20261223)
        for dtype in (np.uint8, np.int16):
            rgb = rng.integers(0, 256, (83, 71, 3), dtype=dtype)
            np.testing.assert_array_equal(channel_mean(rgb), rgb.mean(axis=2))
            np.testing.assert_array_equal(colorful(rgb), np.ptp(rgb, axis=2) > 38)
        levels = np.array([[[0, 38, 11], [0, 39, 13], [253, 254, 255]]], dtype=np.int16)
        self.assertEqual(colorful(levels).tolist(), [[False, True, False]])

    def test_shared_mask_preserves_clipped_geometry_and_reading(self):
        rgb = np.asarray(board_picture().crop((0, 0, 237, 247)), dtype=np.int16)
        grid = (8, 8, 34)
        mask = colorful(rgb)
        self.assertEqual(field_bounds(mask, grid), field_bounds(np.ptp(rgb, axis=2) > 38, grid))
        self.assertEqual(read_visible(rgb, grid, mask), read_visible(rgb, grid))
