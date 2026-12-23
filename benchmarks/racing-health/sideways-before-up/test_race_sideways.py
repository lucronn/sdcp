"""Check the portable racer's one-escape state and its conservative fallbacks."""

from types import SimpleNamespace
import unittest
from unittest.mock import patch
from PIL import Image
import agent


class SidewaysBeforeUpTests(unittest.TestCase):
    def setUp(self):
        self.scroll = agent.RaceScroll()
        self.scroll.escape_scroll_speed = 4
        self.obs = SimpleNamespace(
            frame=40, info={"fps": 20, "grid_frames": 4}, program=[]
        )
        self.keys = [0, 0, 3, 3]
        self.car = (128, 160, 1)
        self.line = Image.new("L", (256, 256))
        self.line.paste(255, (127, 0, 129, 256))
        self.edge = Image.new("L", (256, 256))
        self.edge.putpixel((128, 118), 255)

    def reply(self):
        return agent.sideways_before_up(
            self.keys, self.scroll, self.obs, self.car, self.line, self.edge
        )

    def test_projected_overlap_can_use_a_complete_route_once(self):
        route = {"clear_ticks": 20, "path": [0] * 4 + [0, 2, 2, 0] + [0] * 12}
        with patch.object(agent, "ranked_route", return_value=route) as planner:
            self.assertEqual(self.reply(), [0, 2, 2, 0])
            self.assertIs(self.reply(), self.keys)
            planner.assert_called_once()
        self.scroll.observe_menu(Image.new("L", (256, 256)))
        self.assertFalse(self.scroll.used_sideways_escape)

    def test_interrupted_route_leaves_the_escape_available(self):
        with patch.object(
            agent, "ranked_route", return_value={"clear_ticks": 8, "path": [0] * 8}
        ):
            self.assertIs(self.reply(), self.keys)
        self.assertFalse(self.scroll.used_sideways_escape)

    def test_missing_motion_retains_the_ordinary_reply(self):
        self.scroll.escape_scroll_speed = None
        self.assertIs(self.reply(), self.keys)

    def test_blocked_queue_preserves_the_ordinary_reply(self):
        self.edge.putpixel((128, 156), 255)
        with patch.object(agent, "ranked_route", side_effect=AssertionError):
            self.assertIs(self.reply(), self.keys)

    def test_ambiguous_accepted_keys_preserve_the_ordinary_reply(self):
        self.obs.program = [
            {"keys": ["ArrowDown"], "start_frame": 40, "end_frame": 44}
        ] * 2
        self.assertIs(self.reply(), self.keys)
