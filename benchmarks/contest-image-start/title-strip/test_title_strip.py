import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

import agent


class RacingTitleStrip(unittest.TestCase):
    @staticmethod
    def road(count, difference=81):
        image = Image.new("RGB", (256, 256), (0, 0, 255))
        image.paste((15, 30, 15), agent.RACE_TITLE_BOX)
        pixels = image.load()
        for i in range(count):
            pixels[30 + i % 196, 8 + i // 196] = (15, 120, 15 + difference)
        return image

    def test_exact_color_and_count_boundaries(self):
        for count, level, expected in ((500, 81, False), (501, 80, False), (501, 81, True), (0, 255, False)):
            image = self.road(count, level)
            old = agent.race_colors(image).menu_blue.crop(agent.RACE_TITLE_BOX)
            self.assertEqual(old.histogram()[255] > 500, expected)
            self.assertEqual(agent.race_title_present(image), expected)

    def test_title_skips_road_colors_and_resets(self):
        scroll = agent.RaceScroll()
        scroll.next_full_health = 44
        with patch.object(agent, "track_image", return_value=self.road(501)), patch.object(
            agent, "race_colors", side_effect=AssertionError("unexpected gameplay masks")
        ):
            action = agent.race_action(SimpleNamespace(image=b""), scroll)
        self.assertEqual((action.tool, action.params), ("press_key", {"key": "Space"}))
        self.assertIsNone(scroll.next_full_health)

    def test_returning_title_and_missing_road(self):
        scroll = agent.RaceScroll()
        scroll.next_car = (40, 100, 110)
        with patch.object(agent, "track_image", return_value=self.road(501)), patch.object(
            agent, "race_title_present", side_effect=AssertionError("unexpected shortcut")
        ):
            action = agent.race_action(SimpleNamespace(image=b""), scroll)
            self.assertEqual(action.params, {"key": "Space"})
            self.assertIsNone(scroll.next_car)
        with patch.object(agent, "track_image", return_value=None):
            self.assertEqual(agent.race_action(SimpleNamespace(image=b""), scroll).tool, "skip")
