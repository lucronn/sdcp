import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
import agent


class TurnTimingTest(unittest.TestCase):
    def setUp(self):
        self.mask = Image.new('L', (256, 256))
        self.player = (100, 100, .8)
        self.obs = SimpleNamespace(info={'grid_frames': 4}, frame=20, program=[])

    def retime(self, plan):
        return agent.retime_racing_turn(self.mask, self.player, self.obs, 6, plan)

    def test_timing_delays_real_first_contact(self):
        self.mask.putpixel((115, 70), 255)
        plan = [2, 0, 0, 0]
        result = self.retime(plan)
        self.assertEqual(result[0], 0)
        self.assertEqual(sorted(result), sorted(plan))
        clear = lambda path: agent.side_clear_ticks(self.mask, self.player, self.obs, 6, path)
        self.assertGreater(clear(result), clear(plan))

    def test_clear_road_keeps_the_original_object(self):
        plan = [1, 0, 3, 0]
        self.assertIs(self.retime(plan), plan)

    def test_a_body_hit_or_missing_clock_cannot_authorize_a_change(self):
        self.mask.putpixel((106, 70), 255)
        plan = [2, 0, 0, 0]
        self.assertIs(self.retime(plan), plan)
        self.obs.info['grid_frames'] = 3
        self.assertIs(self.retime(plan), plan)

    def test_requires_both_an_idle_tick_and_a_lateral_key(self):
        with patch.object(agent, 'side_clear_ticks', side_effect=AssertionError):
            for plan in (None, [], [0, 0, 0, 0], [0, 3, 0, 4], [2, 1, 3, 4]):
                self.assertIs(self.retime(plan), plan)

    def test_preserves_order_and_minimizes_displacement_on_ties(self):
        plan = [0, 2, 0, 3]
        def score(_hazards, _player, _obs, _speed, moves):
            self.assertEqual([key for key in moves if key], [2, 3])
            return 1 if moves == plan else 3
        with patch.object(agent, 'side_clear_ticks', score):
            self.assertEqual(self.retime(plan), [2, 0, 0, 3])

    def test_ties_and_replacement_body_hits_preserve_the_original(self):
        plan = [0, 2, 0, 0]
        with patch.object(agent, 'side_clear_ticks', side_effect=[1, 1, -1, 1]):
            self.assertIs(self.retime(plan), plan)
