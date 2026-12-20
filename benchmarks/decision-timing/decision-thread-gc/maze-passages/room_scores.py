"""Compare both notebooks to an independent small-room movement model."""

import unittest
from functools import lru_cache

import agent

from test_passages import expected


def reference(layout):
    rows = [expected(layout, p) for p in range(len(layout))]

    @lru_cache(None)
    def catch(destination, flower, horizon):
        if destination == flower:
            return 1.0
        if horizon == 1:
            return 0.0
        possible = [p for p in rows[flower][1] if p != destination] or [flower]
        return (
            0.93
            * sum(best(destination, p, horizon - 1) for p in possible)
            / len(possible)
        )

    @lru_cache(None)
    def best(player, flower, horizon):
        distance = abs(player % 30 - flower % 30) + abs(player // 30 - flower // 30)
        if distance == 1:
            return 1.0
        return max(
            (catch(dest, flower, horizon) for dest, _ in rows[player][0]), default=0.0
        )

    return catch


class TestFlowerOdds(unittest.TestCase):
    def test_exact_probabilities_for_small_rooms_and_stairs(self):
        for layout in (
            (0,),
            (0, 2, 0, 0, 1),
            (0, 0, 1, 0, 2),
            (0,) * 3 + (1,) * 26 + (0, 0, 0),
            (0, 2, 0, 1, 0, 0, 1, 0),
        ):
            _, actual = agent.flower_intercept_board(layout)
            model = reference(layout)
            for p, p_kind in enumerate(layout):
                for f, f_kind in enumerate(layout):
                    if p_kind or f_kind:
                        continue
                    for horizon in range(1, 6):
                        self.assertEqual(
                            actual(p, f, horizon).hex(),
                            model(p, f, horizon).hex(),
                            (layout, p, f, horizon),
                        )


if __name__ == "__main__":
    unittest.main()
