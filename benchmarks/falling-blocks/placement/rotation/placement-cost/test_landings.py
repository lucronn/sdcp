"""Check the optimized search against the original across legal and obstructed poses."""

import random
import unittest

from replay import players

SHAPES = (
    ((0, 0), (1, 0), (2, 0), (3, 0)),
    ((0, 0), (1, 0), (0, 1), (1, 1)),
    ((1, 0), (0, 1), (1, 1), (2, 1)),
    ((0, 0), (0, 1), (1, 1), (2, 1)),
    ((2, 0), (0, 1), (1, 1), (2, 1)),
    ((1, 0), (2, 0), (0, 1), (1, 1)),
    ((0, 0), (1, 0), (1, 1), (2, 1)),
)


class LandingEquivalence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manager = players()
        cls.modules = manager.__enter__()
        cls.addClassCleanup(manager.__exit__, None, None, None)

    def compare(self, piece, pile, width, height):
        old = self.modules["previous"].placement(piece, pile, width, height)
        new = self.modules["candidate"].placement(piece, pile, width, height)
        self.assertEqual(old, new, (piece, pile, width, height))

    def test_wall_floor_and_overhang(self):
        for shape in SHAPES:
            for pile in (
                set(),
                {(3, 3), (4, 3), (4, 4)},
                {(x, y) for x in range(1, 6) for y in (6, 7)},
            ):
                width, height = 6, 8
                for turns in range(4):
                    for y in (0, 2, 3, height - 2):
                        for left in (0, width - max(x for x, _ in shape) - 1):
                            self.compare(
                                {(x + left, r + y) for x, r in shape},
                                pile,
                                width,
                                height,
                            )
                    shape = self.modules["previous"].normalize(
                        [(-y, x) for x, y in shape]
                    )

    def test_different_piles_and_dimensions(self):
        rng = random.Random(923)
        for _ in range(550):
            width, height = rng.randrange(4, 12), rng.randrange(6, 22)
            shape = rng.choice(SHAPES)
            bottom = rng.randrange(height)
            pile = {
                (x, y)
                for y in range(bottom, height)
                for x in range(width)
                if rng.random() < 0.45
            }
            left = rng.randrange(width - max(x for x, _ in shape))
            top = rng.randrange(height)
            self.compare({(x + left, y + top) for x, y in shape}, pile, width, height)

    def test_reuse_stops_at_the_highest_obstruction(self):
        mod = self.modules["candidate"]
        mod.clear_landing_scores.cache_clear()
        pile = {(4, 7), (4, 8), (5, 8)}
        for left, top in ((0, 0), (3, 3)):
            self.compare({(left + x, top) for x in range(4)}, pile, 10, 20)
        self.assertEqual(mod.clear_landing_scores.cache_info().hits, 1)
        self.compare({(x, 4) for x in range(4)}, pile, 10, 20)
        self.assertEqual(mod.clear_landing_scores.cache_info().hits, 1)


if __name__ == "__main__":
    unittest.main()
