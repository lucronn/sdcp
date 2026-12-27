"""Make the resolution preference expire as soon as the current evidence breaks."""
from io import BytesIO
import unittest
from unittest.mock import patch

from PIL import Image

import agent
from jpeg_rows import RGBFrame


class StairReadTests(unittest.TestCase):
    def test_full_reader_rechecks_current_floor_and_staircase(self):
        stream = BytesIO()
        Image.new("RGB", (1600, 1000), "black").save(stream, "JPEG")
        jpeg = stream.getvalue()
        frame = RGBFrame((1600, 1000), bytes(1600 * 1000 * 3), None)
        for floor, exit_index, battery, keep in ((5, 485, 8, True), (5, 486, 8, False),
                                                 (6, 485, 8, False), (5, None, 8, False),
                                                 (5, 485, 0, False)):
            with self.subTest(floor=floor, exit=exit_index, battery=battery):
                readings = agent.DungeonReadings()
                readings.full_exit = (5, 485)
                cells = ["."] * 600
                cells[0] = "@"
                if exit_index is not None:
                    cells[exit_index] = ">"
                hud = dict(floor=floor, battery=battery, nutrients=3, score=3*floor)
                with (patch.object(agent, "reduced_dungeon_scene") as reduced,
                      patch.object(readings, "read_hud", return_value=hud),
                      patch.object(agent, "dungeon_classes", return_value=cells),
                      patch("jpeg_rows.read_rgb_source", return_value=frame) as decode):
                    self.assertEqual(agent.dungeon_scene(jpeg, readings), (cells, hud))
                    reduced.assert_not_called()
                    decode.assert_called_once_with(jpeg, 1600, 1000)
                self.assertEqual(readings.full_exit, (5, 485) if keep else None)

    def test_missing_decoder_drops_preference(self):
        stream = BytesIO()
        Image.new("RGB", (1600, 1000), "black").save(stream, "JPEG")
        readings = agent.DungeonReadings()
        readings.full_exit = (5, 485)
        with patch("jpeg_rows.read_rgb_source", return_value=None):
            _, hud = agent.dungeon_scene(stream.getvalue(), readings)
        self.assertEqual(hud, {})
        self.assertIsNone(readings.full_exit)
        self.assertIsNone(agent.DungeonReadings().full_exit)
