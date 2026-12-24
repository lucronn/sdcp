"""The last hop uses only visible support, the player's extent and the motion clock."""
from types import SimpleNamespace
import unittest

import numpy as np

from moving_lanes import Lane, departure_move


class DepartureTests(unittest.TestCase):
    def move(self, *, x=126.5, speed=20., hidden=range(119,137), width=300,
             goals=((113,138),(200,226)), support=((80,170),), uncertainty=.025, row=1):
        visible = np.ones((3,width), dtype=bool)
        visible[row,list(hidden)] = False
        board = SimpleNamespace(row=row, x=x, pitch=25., width=width, visible=visible, goals=goals)
        return departure_move(board, [Lane('goal',0,goals),Lane('water',speed,support)],
                              .2,.275,uncertainty)

    def test_sideways_against_drift_then_wait_in_either_direction(self):
        self.assertEqual(self.move(), (0,-1))
        self.assertEqual(self.move(x=173.5, speed=-20., hidden=range(163,181),
                                   goals=((162,187),(74,100)), support=((130,220),)), (0,1))

    def test_wait_without_a_sideways_hop(self):
        self.assertEqual(self.move(goals=((129,156),)), (0,0))

    def test_safe_now_or_unreachable_keeps_original_decision(self):
        self.assertIsNone(self.move(goals=((120,150),)))
        self.assertIsNone(self.move(goals=((113,138),),support=((118,138),)))
        self.assertIsNone(self.move(goals=((104,118),)))
        self.assertIsNone(self.move(goals=((129,142),)))

    def test_a_gap_in_the_log_cannot_be_crossed_on_credit(self):
        self.assertIsNone(self.move(goals=((113,138),), support=((80,115),(118,150))))

    def test_ambiguous_measurements_keep_the_original_decision(self):
        for hidden in ((),(119,136),range(128,138),range(0,137),range(100,136)):
            with self.subTest(hidden=hidden):
                self.assertIsNone(self.move(hidden=hidden))
        self.assertIsNone(self.move(speed=0))
        self.assertIsNone(self.move(row=2))
        self.assertIsNone(self.move(uncertainty=.3))


if __name__ == '__main__':
    unittest.main()
