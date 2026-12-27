import unittest
from unittest.mock import patch

from PIL import Image

import agent


class RacingFillRowTests(unittest.TestCase):
    def damaged(self, x=125, y=183):
        ink = Image.new("L", (256, 256))
        ink.paste(255, (x - 8, y - 9, x + 8, y + 7))
        fill = Image.new("L", ink.size)
        fill.paste(255, (x - 8, y, x + 8, y + 7))
        return ink, fill

    def test_visible_bottom_shifts_only_the_sample(self):
        ink, fill = self.damaged()
        self.assertEqual(agent.racing_fill_row(ink, fill, 125, 183), 182)
        self.assertEqual(agent.racing_fill_row(ink, fill, 125, 182), 182)
        # Two missing cap pixels still leave nine witnesses.
        ink.paste(0, (120, 176, 122, 177))
        self.assertEqual(agent.racing_fill_row(ink, fill, 125, 183), 182)
        ink.putpixel((122, 176), 0)
        self.assertEqual(agent.racing_fill_row(ink, fill, 125, 183), 183)

    def test_require_dark_cap_solid_foot_and_clear_exterior(self):
        for mask, x, y, value in (("fill", 129, 176, 255), ("ink", 120, 190, 255),
                                  ("ink", 130, 191, 255), ("ink", 125, 190, 255),
                                  ("fill", 122, 188, 0), ("fill", 130, 189, 0)):
            with self.subTest(mask=mask, x=x, y=y):
                ink, fill = self.damaged()
                target = ink if mask == "ink" else fill
                target.putpixel((x, y), value)
                self.assertEqual(agent.racing_fill_row(ink, fill, 125, 183), 183)

    def test_clipped_panel_and_missing_car(self):
        for x, y in ((7, 200), (249, 200), (80, 136), (80, 248)):
            ink, fill = self.damaged(x, y)
            self.assertEqual(agent.racing_fill_row(ink, fill, x, y), y)
        empty = Image.new("L", (256, 256))
        self.assertIsNone(agent.track_player(empty, empty))

    def test_ambiguous_detector_keeps_original_sample(self):
        ink, fill = self.damaged()
        ink.paste(255, (155, 174, 171, 190))
        with patch.object(agent, "partly_visible_square", return_value=(125, 55)):
            self.assertEqual(agent.track_player(ink, fill), (125, 183, 77 / 143))

    def test_geometry_is_independent_of_the_sample_row(self):
        ink, fill = self.damaged()
        with patch.object(agent, "racing_fill_row", return_value=181):
            self.assertEqual(agent.track_player(ink, fill), (125, 182, 55 / 143))
