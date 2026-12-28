"""Negative controls for incomplete borders and uniform corner colors."""
import unittest

from PIL import Image, ImageDraw

import agent
import test_motion


class AlignmentTests(unittest.TestCase):
    def test_stationary_corners_do_not_establish_a_grid(self):
        board = Image.new("RGB", (416, 416), (42,) * 3)
        ImageDraw.Draw(board).rectangle((15, 15, 93, 93), fill=(212,) * 3)
        self.assertIsNone(agent.slide_edges(board, test_motion.MotionChecks.geometry))
        motion = agent.SlideInMotion.watch(
            board, test_motion.MotionChecks.geometry, test_motion.MotionChecks.board, 0, test_motion.receipt(4, "skip"))
        self.assertIsNotNone(motion)
        self.assertFalse(motion.on_grid(board))

    def test_one_obscured_edge_vs_two(self):
        example = test_motion.MotionChecks()
        example.setUp()
        image = example.base
        reference = agent.slide_edges(image, example.geometry)
        self.assertIsNotNone(reference)
        for i in (0, 1):
            x = 54 + 96 * i
            ImageDraw.Draw(image).line((x, 0, x, 22), fill=(42,) * 3)
            self.assertEqual(agent.slide_edges_visible(image, example.geometry, reference), i == 0)

    def test_offset_outside_tolerance(self):
        example = test_motion.MotionChecks()
        example.setUp()
        image = example.base
        reference = agent.slide_edges(image, example.geometry)
        for shift in (1, 2, 3, 4):
            for col in (0, 1):
                x = 54 + 96 * col
                shade = 212 if col == 0 else 164
                ImageDraw.Draw(image).line((x, 15 - shift, x, 15), fill=(shade,) * 3)
            self.assertEqual(agent.slide_edges_visible(image, example.geometry, reference), shift <= 2)
