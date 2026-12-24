import unittest
from unittest.mock import patch

import numpy as np

import change_scan
import crate_puzzle as crates


class WallScanlinesTest(unittest.TestCase):
    def test_every_sample_matches_signed_definition_on_odd_dimensions(self):
        rng = np.random.default_rng(9)
        for height, width in ((1,1), (17,13), (64,31), (89,91)):
            rgb = rng.integers(0,256,(height,width,3),dtype=np.uint8)
            rgb[0,:min(width,6)] = [(105,105,105),(106,100,94),(165,171,177),
                                     (166,166,166),(106,99,99),(160,166,173)][:min(width,6)]
            r,g,b = rgb.astype(np.int16).transpose(2,0,1)
            gray = (r>105) & (r<166) & (abs(r-g)<7) & (abs(g-b)<7)
            for step in (1,4,7):
                self.assertEqual(change_scan.neutral_scanlines(rgb.tobytes(),width,height,step,106,165,6),
                                 (gray[::step].tobytes(),gray.T[::step].tobytes()))

    def test_changed_axis_and_size_invalidate_previous_evidence(self):
        rgb = np.zeros((103,111,3),dtype=np.uint8)
        for x in range(8,90,18):
            for y in range(8,90,18):
                rgb[y:y+12,x:x+12] = 135
        reg = crates.WallRegistration()
        def actual(image):
            return reg.locate(image.tobytes(),image)
        expected = crates.geometry(rgb.astype(np.int16))
        self.assertIsNotNone(expected)
        with patch.object(crates,'centers_from_lines',wraps=crates.centers_from_lines) as centers:
            self.assertEqual(actual(rgb),expected)
            self.assertEqual(centers.call_count,2)
            rgb[1,1] = 140  # outside both sets of lines
            self.assertEqual(actual(rgb),expected)
            self.assertEqual(centers.call_count,2)
            rgb[0,1] = 140  # horizontal line only
            self.assertEqual(actual(rgb),expected)
            self.assertEqual(centers.call_count,3)
            rgb[1,0] = 140  # vertical line only
            self.assertEqual(actual(rgb),expected)
            self.assertEqual(centers.call_count,4)
            self.assertEqual(actual(rgb[:-1]),expected)
            self.assertEqual(centers.call_count,6)
        self.assertIsNone(actual(np.zeros_like(rgb)))
        self.assertEqual(actual(rgb),expected)

    def test_optional_reader_and_bad_geometry(self):
        rgb=np.zeros((29,31,3),dtype=np.uint8)
        self.assertIsNone(change_scan.neutral_scanlines(rgb.tobytes(),30,29,4,106,165,6))
        self.assertIsNone(change_scan.neutral_scanlines(rgb.tobytes(),31,29,0,106,165,6))
        with patch.object(change_scan,'neutral_line_reader',return_value=None):
            with patch.object(crates,'geometry',wraps=crates.geometry) as original:
                self.assertIsNone(crates.WallRegistration().locate(rgb.tobytes(),rgb))
                self.assertEqual(original.call_count,1)
