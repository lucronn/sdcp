"""Regression checks for an obscured route and trailing neutral keys in a racing reply."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
import agent


class CameraEscapeTests(unittest.TestCase):
    def test_fourth_tick_remains_neutral(self):
        expected = [[], ["ArrowLeft"], ["ArrowLeft"], []]
        action = SimpleNamespace(
            tool="sequence", params={"steps": agent.race_key_steps(expected)}
        )
        self.assertEqual(agent.escape_reply_keys(action, 4), expected)

    def test_two_axis_reply_is_left_with_ordinary_driver(self):
        action = SimpleNamespace(
            tool="sequence",
            params={
                "steps": [{"duration_frames": 4, "keys": ["ArrowUp", "ArrowRight"]}]
            },
        )
        self.assertIsNone(agent.escape_reply_keys(action, 4))

    def test_both_readers_cover_fractional_visible_edges(self):
        mask = Image.new("L", (256, 256))
        mask.putpixel((63, 80), 255)
        for numpy in (agent.np, None):
            with patch.object(agent, "np", numpy):
                clear = agent.projected_clearance(mask, 5.5)
                self.assertFalse(clear(64, 8, 2))
                self.assertFalse(clear(64, 94, 1))
                self.assertTrue(clear(64, 98, 1))

    def test_clear_route_keeps_stationary_car_on_stripe(self):
        route = agent.longest(lambda x, y, t: True, (128, 220, 1), [[]] * 4, 128)
        self.assertEqual(route["path"], [0] * 20)
        self.assertEqual(route["clear_ticks"], 20)

    def test_blockage_in_already_committed_keys_stops_search(self):
        route = agent.longest(lambda x, y, t: t != 3, (128, 220, 1), [[]] * 4, 128)
        self.assertTrue(route["prefix_blocked"])
        self.assertEqual(route["clear_ticks"], 2)
