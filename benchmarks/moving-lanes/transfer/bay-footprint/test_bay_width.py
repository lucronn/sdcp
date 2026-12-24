from types import SimpleNamespace
import unittest

import numpy as np

from moving_lanes import Lane, wait_for_bay_width


class BayWidthTests(unittest.TestCase):
    def wait(self, x=38., speed=10., goals=((39, 49),), support=((10, 70),),
             hidden=(35, 36, 37, 38, 39, 40), row=1, uncertainty=.025):
        visible = np.ones((3, 80), dtype=bool)
        visible[1, list(hidden)] = False
        board = SimpleNamespace(x=x, row=row, width=80, pitch=10., visible=visible, goals=goals)
        lanes = [Lane('goal', 0., goals), Lane('water', speed, support)]
        return wait_for_bay_width(board, lanes, .2, .3, uncertainty)

    def test_both_directions_can_carry_the_footprint_inside(self):
        self.assertTrue(self.wait())
        self.assertTrue(self.wait(x=42., speed=-10., goals=((31,41),), hidden=range(39,45)))

    def test_keep_a_jump_that_already_fits_or_never_fits(self):
        self.assertFalse(self.wait(goals=((37,49),)))
        self.assertFalse(self.wait(goals=((39,45),)))
        self.assertFalse(self.wait(goals=((39,41),(45,52))))
        self.assertFalse(self.wait(speed=0))

    def test_wait_needs_an_observed_piece_and_support(self):
        for hidden in ((), (35,40), range(0,41), range(40,46)):
            self.assertFalse(self.wait(hidden=hidden))
        self.assertFalse(self.wait(support=()))
        self.assertFalse(self.wait(support=((39,75),)))
        self.assertFalse(self.wait(row=2))
        self.assertFalse(self.wait(uncertainty=.2))
