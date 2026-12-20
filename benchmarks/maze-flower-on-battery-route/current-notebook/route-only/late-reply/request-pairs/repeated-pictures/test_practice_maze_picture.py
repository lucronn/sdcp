"""Regression tests for practice-only maze evidence reuse."""
from io import BytesIO
from types import ModuleType, SimpleNamespace
import sys
import unittest
from unittest.mock import Mock, patch

from PIL import Image

from practice_maze_picture import MazePictureReader


def picture(color, kind="JPEG"):
    stream = BytesIO()
    Image.new("RGB", (16, 12), color).save(stream, format=kind)
    return stream.getvalue()


class MazePictureReadings(unittest.TestCase):
    def setUp(self):
        self.hud = Mock(return_value={"floor": 3})
        self.scene = Mock(return_value=(["@"], {"floor": 3}))
        modules = {name: ModuleType(name) for name in ("agent", "dungeon_movement")}
        modules["agent"].dungeon_scene = self.scene
        modules["dungeon_movement"].pictured_hud = self.hud
        stub = patch.dict(sys.modules, modules)
        stub.start()
        self.addCleanup(stub.stop)

    def test_equal_bytes_reuse_two_readings_but_new_episode_reads_again(self):
        jpeg, other = picture("red"), picture("blue")
        reader = MazePictureReader(SimpleNamespace(terrain_view=None))
        first = reader.read(jpeg)
        self.assertEqual(first, reader.read(bytes(bytearray(jpeg))))
        reader.read(other)
        reader.read(jpeg)
        self.assertEqual(self.hud.call_count, 3)
        self.assertEqual(self.scene.call_count, 3)
        self.assertEqual(MazePictureReader().read(jpeg), (first[0], None))
        self.assertEqual(self.hud.call_count, 4)

    def test_png_mutable_and_oversized_inputs_are_reread(self):
        reader = MazePictureReader()
        for raw in (picture("red", "PNG"), bytearray(picture("red")), b"\xff\xd8" + bytes(4*1024*1024)):
            reader.read(raw)
            reader.read(raw)
        self.assertEqual(self.hud.call_count, 6)

    def test_failed_changed_picture_invalidates_the_previous_reading(self):
        a, b = picture("red"), picture("blue")
        reader = MazePictureReader(SimpleNamespace(terrain_view=None))
        self.scene.side_effect = [(["@"], {}), ValueError("damaged"), (["@"], {})]
        reader.read(a)
        with self.assertRaises(ValueError):
            reader.read(b)
        reader.read(a)
        self.assertEqual(self.scene.call_count, 3)

