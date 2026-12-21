"""Check the pixel witness and compare the packed lookahead with literal cell drops."""

import random
import unittest
from types import SimpleNamespace

import numpy as np

from falling_blocks import (
    PreviewWitness,
    columns_after,
    evaluate,
    following_value,
    landed,
    pictured_preview,
    rotations,
)


SQUARE = ((0, 0), (0, 1), (1, 0), (1, 1))
ELBOW = ((0, 0), (0, 1), (0, 2), (1, 2))
TEE = ((0, 0), (1, 0), (1, 1), (2, 0))


class PreviewTests(unittest.TestCase):
    def test_discovery_and_ambiguity(self):
        pitch = 12
        rgb = np.full((150, 300, 3), 225, dtype=np.uint8)
        grid = SimpleNamespace(xs=np.arange(100, 208, pitch), edges=(90, 0, 208, 149))

        def draw(left, cells):
            for x, y in cells:
                i, j = left + x * pitch, 20 + y * pitch
                rgb[j : j + pitch - 1, i : i + pitch - 1] = (173, 22, 188)

        draw(114, SQUARE)
        self.assertIsNone(pictured_preview(rgb, grid))
        draw(24, TEE)
        self.assertEqual(pictured_preview(rgb, grid)[0], TEE)
        draw(228, ELBOW)
        self.assertIsNone(pictured_preview(rgb, grid))

    def test_requires_a_witnessed_spawn(self):
        seen = PreviewWitness()
        a = (ELBOW, (40, 40), 12)
        b = (SQUARE, (44, 48), 12)
        c = (TEE, (48, 40), 12)
        self.assertIsNone(seen.read(set(), TEE, a))
        self.assertIsNone(seen.read(set(), TEE, a))
        self.assertEqual(seen.read({(0, 18)}, ELBOW, b), SQUARE)
        self.assertIsNone(seen.read({(0, 18)}, ELBOW, None))
        self.assertIsNone(seen.read({(0, 18)}, ELBOW, b))
        self.assertIsNone(seen.read({(1, 18)}, TEE, c))  # Last preview was a square.
        self.assertIsNone(seen.read({(2, 18)}, TEE, (SQUARE, (200, 45), 12)))

    def test_packed_score_matches_full_cell_simulation(self):
        rng = random.Random(2308)
        for _ in range(65):
            width, height = 7, 12
            pile = {
                (x, y)
                for x in range(width)
                for y in range(height - rng.randrange(6), height)
                if rng.random() < 0.9
            }
            complete = {
                y for y in range(height) if all((x, y) in pile for x in range(width))
            }
            after = {
                (x, y + sum(line > y for line in complete))
                for x, y in pile
                if y not in complete
            }
            columns = columns_after(pile, width, height)
            self.assertEqual(
                after,
                {
                    (x, y)
                    for x, c in enumerate(columns)
                    for y in range(height)
                    if c & (1 << (height - 1 - y))
                },
            )
            for preview in (SQUARE, ELBOW, TEE):
                values = []
                for shape in rotations(preview):
                    for x in range(width - max(dx for dx, _ in shape)):
                        final = landed(after, shape, x, 0, height)
                        if final:
                            values.append(evaluate(after | final, width, height))
                self.assertAlmostEqual(
                    following_value(columns, preview, height), max(values)
                )
