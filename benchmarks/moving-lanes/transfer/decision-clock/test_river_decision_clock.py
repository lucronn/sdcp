from types import SimpleNamespace
import unittest

from moving_lanes import Lane, timed_river_move


UP, WAIT, LEFT = (-1, 0), (0, 0), (0, -1)


class RiverDecisionClockTests(unittest.TestCase):
    def choose(self, x=37., speed=10., goals=((40.,44.),), previous=UP, supports=((5.,95.),),
               turn=.2, delay=.3, uncertainty=.025):
        board = SimpleNamespace(row=1, divider=2, width=100., pitch=10., x=x, goals=goals)
        lanes = [Lane('goal',0.,goals), Lane('water',speed,supports)]
        return timed_river_move(board,lanes,turn,delay,uncertainty,previous)

    def test_wait_one_turn_for_a_short_opening_in_both_directions(self):
        # 37 + 10 * .30 = 40 falls on the edge. Waiting .20 puts the center
        # at 42 on contact. Waiting .40 puts it on the far edge instead.
        self.assertEqual(self.choose(),WAIT)
        self.assertEqual(self.choose(x=63.,speed=-10.,goals=((56.,60.),)),WAIT)

    def test_even_slot_route_or_equal_previous_first_step_keeps_release(self):
        self.assertEqual(self.choose(goals=((38.,42.),),previous=LEFT),LEFT)
        self.assertEqual(self.choose(previous=WAIT),WAIT)

    def test_witness_requires_bay_support_and_visible_edges(self):
        self.assertEqual(self.choose(goals=()),UP)
        self.assertEqual(self.choose(supports=()),UP)
        self.assertEqual(self.choose(x=2.,goals=((5.,9.),)),UP)
        self.assertEqual(self.choose(delay=.4),UP)

    def test_a_barely_visible_edge_is_not_a_safe_landing(self):
        self.assertEqual(self.choose(goals=((40.3,43.7),)),UP)
