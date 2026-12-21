from collections import namedtuple
from io import BytesIO
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from agent import Agent, RaceScroll, line_race_brief, possible_road_brief, race_action


class PicturedRaceTests(unittest.TestCase):
    controls = "space starts the game. steer with the arrows."
    goal = "earn points by following the painted stripe."

    def test_require_a_driving_goal_and_compatible_controls(self):
        self.assertTrue(possible_road_brief(self.controls, self.goal))
        self.assertTrue(possible_road_brief("cursor keys to drive. space to begin.",
                                            "avoid obstacles while following the lane to earn points."))
        for goal in ("collect coins while crossing the stripe for points.",
                     "do not follow the lane to earn points.",
                     "earn points by following the line and collecting cards. avoid blue squares.",
                     "follow the lane for points until asked to leave the lane."):
            self.assertFalse(possible_road_brief(self.controls, goal))
        for controls in ("space starts the game. steer with the mouse.",
                         "arrow keys to steer. space to pause.",
                         "space starts. cursor keys change radio stations. steer with the mouse."):
            self.assertFalse(possible_road_brief(controls, self.goal))
        self.assertFalse(line_race_brief(dict(controls=self.controls,
            description="Avoid the green line, blue squares and orange blocks for points.")))

    def test_public_purple_picture_under_reworded_instructions(self):
        picture = Path(__file__).parent / "fixtures/off-line-purple.jpg"
        obs = SimpleNamespace(image=picture.read_bytes(), frame=64, elapsed_s=3.2, program=[],
            info=dict(description=self.goal, controls=self.controls, grid_frames=4))
        protocol = SimpleNamespace(Action=namedtuple("Action", "tool params"))
        with patch.dict(sys.modules, {"gga.protocol": protocol}):
            expected = race_action(obs, RaceScroll())
            self.assertEqual(expected.tool, "sequence")
            self.assertEqual(Agent().step(obs, None), expected)

    def test_unconfirmed_pictures_leave_motion_unmodified(self):
        protocol = SimpleNamespace(Action=namedtuple("Action", "tool params"))
        field = Image.new("RGB", (256, 256), (254, 222, 173))
        draw = ImageDraw.Draw(field)
        draw.rectangle((15, 10, 240, 40), fill="blue")
        draw.rectangle((100, 170, 117, 187), fill="blue")
        buf = BytesIO()
        field.save(buf, "JPEG")
        scroll = RaceScroll()
        scroll.next_car = (12, 100, 180)
        scroll.next_full_health = 12
        with patch.dict(sys.modules, {"gga.protocol": protocol}):
            for data in (buf.getvalue(), b"broken JPEG"):
                obs = SimpleNamespace(image=data, frame=12)
                self.assertIsNone(race_action(obs, scroll, require_match=True))
                self.assertEqual(scroll.next_car, (12, 100, 180))
                self.assertEqual(scroll.next_full_health, 12)
