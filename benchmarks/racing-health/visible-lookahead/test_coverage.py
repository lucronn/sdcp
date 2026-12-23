"""Compare all planners against every legal path on a short scrolling camera."""
import itertools
import random
import unittest
from unittest.mock import patch

import agent
import mask_windows


def every_path(hit, gain, ys, shifts, columns, bias, start, phase):
    moves = [(0, 0, 0.), (-1, 0, .045), (1, 0, .045), (0, -1, .45), (0, 1, .45)]
    legal = []
    for path in itertools.product(range(5), repeat=len(shifts)):
        x, y = start
        spent = phase != 0
        inside = phase == 1
        prices = []
        for tick, direction in enumerate(path):
            dx, dy, cost = moves[direction]
            x, y = x + dx, y + dy
            if not (0 <= x < len(columns) and 0 <= y < len(ys)):
                break
            row = ys[y] - shifts[tick]
            overlap = bool(hit[row] & (1 << x))
            hazard = 15. if spent and not inside else .75
            price = columns[x] + (hazard if overlap else 0.) - (1. if gain[row] & (1 << x) else 0.)
            inside = overlap and (inside or not spent)
            spent |= overlap
            prices.append((price, bias[tick * len(ys) + y], cost))
        else:
            total = 0.
            for price, row_bias, cost in reversed(prices):
                total = ((total + price) + row_bias) + cost
            legal.append((total, path))
    return list(min(legal)[1])


class PicturedRoadTests(unittest.TestCase):
    def test_first_unpictured_pixel(self):
        self.assertIsNone(agent.pictured_track_rows([10, 16], [1, 2], [.1, .8]))
        self.assertEqual(agent.pictured_track_rows([10, 16], [2, 3, 11], [.1, .8]),
                         [.1, .8, .1+.45, .8, .1+.45, .8+.45])

    def test_paths_from_independent_enumeration(self):
        ys, shifts, columns, rows = [8, 14], [0, 2, 6, 8], [0., .91, 1.77], [.14, .02]
        bias = agent.pictured_track_rows(ys, shifts, rows)
        rng = random.Random(1729)
        for index in range(40):
            hit = {y-shift: rng.randrange(8) for shift in shifts for y in ys}
            gain = {row: rng.randrange(8) for row in hit}
            start = (rng.randrange(3), rng.randrange(2))
            phase = (None, 0, 1, 2)[index % 4]
            expected = every_path(hit, gain, ys, shifts, columns, bias, start, phase)
            args = (hit, gain, ys, shifts, columns, rows, *start, len(shifts))
            contact = None if phase is None else (phase, .75)
            with self.subTest(index=index, phase=phase):
                self.assertEqual(mask_windows.footprint_route(*args, penalty_cost=15., credit_value=1.,
                    horizontal=.045, vertical=.45, first_contact=contact, layer_rows=bias), expected)
                if phase is not None:
                    self.assertEqual(agent.contact_course_plan(*args, 15., 1., contact, bias), expected)
                else:
                    field = agent.track_cost_rows(hit, gain, columns, 1., 15.)
                    for solver in (agent.scalar_course_plan, agent.array_course_plan):
                        self.assertEqual(solver(3, ys, [0, *shifts], field, rows, *start, len(shifts), bias), expected)

    def test_optional_native_entry_point(self):
        args = ({0: 0}, {0: 0}, [0], [0], [0.], [0.], 0, 0, 1)
        prices = dict(penalty_cost=15., credit_value=1., horizontal=.045, vertical=.45)
        with patch.object(mask_windows, 'native_route', return_value=None):
            self.assertIsNone(mask_windows.footprint_route(*args, **prices, layer_rows=[.45]))
        self.assertIsNone(mask_windows.footprint_route(*args, **prices, layer_rows=[]))
        self.assertEqual(mask_windows.footprint_route(*args, **prices), [0])
