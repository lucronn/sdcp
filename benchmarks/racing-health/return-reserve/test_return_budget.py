"""Check the column price against the actual sequence of six-pixel landings."""
import unittest
from math import ceil
from agent import racing_detour_budget, racing_detour_ticks


def explicit(start, target, center):
    if abs(target-center) <= 7:
        return 0
    here = start
    count = 0
    while here != target:
        here += 6 if target > here else -6
        count += abs(here-center) > 7
    while abs(here-center) > 7:
        here += 6 if center > here else -6
        count += abs(here-center) > 7
    return count


class ReturnBudget(unittest.TestCase):
    def test_projected_columns_match_individual_landings(self):
        for center in (124,128.5,131):
            for start in range(77,179):
                for delta in range(-11,12):
                    target = start + 6*delta
                    self.assertEqual(explicit(start,target,center),racing_detour_ticks(start,target,center))

    def test_direction_of_travel(self):
        self.assertEqual(racing_detour_ticks(128,152,128),5)
        self.assertEqual(racing_detour_ticks(158,152,128),3)
        self.assertEqual(racing_detour_ticks(98,152,128),8)

    def test_budget_has_one_row_of_margin(self):
        self.assertEqual(racing_detour_budget(0),0)
        self.assertEqual(racing_detour_budget(1/13),0)
        self.assertEqual(racing_detour_budget(.38),12)
