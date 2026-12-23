"""Installed notebook checks for full, shortened and already blocked routes."""

import unittest
import agent


class RankedRouteTests(unittest.TestCase):
    def test_idle_on_clear_stripe(self):
        route = agent.longest(lambda x, y, t: True, (128, 160, 1), [[]] * 4, 128)
        self.assertEqual(
            route,
            {
                "clear_ticks": 20,
                "prefix_blocked": False,
                "path": [0] * 20,
                "off_stripe_ticks": 0,
                "input_ticks": 0,
            },
        )

    def test_use_longest_reachable_prefix(self):
        route = agent.longest(lambda x, y, t: t < 6, (128, 160, 1), [[]] * 4, 128)
        self.assertEqual(
            route,
            {
                "clear_ticks": 5,
                "prefix_blocked": False,
                "path": [0] * 5,
                "off_stripe_ticks": 0,
                "input_ticks": 0,
            },
        )

    def test_blocked_accepted_key(self):
        route = agent.longest(
            lambda x, y, t: x < 134, (128, 160, 1), [[], ["ArrowRight"]], 128
        )
        self.assertEqual(
            route,
            {
                "clear_ticks": 1,
                "prefix_blocked": True,
                "first_blocked_center": [134, 160],
                "path": [0],
            },
        )
