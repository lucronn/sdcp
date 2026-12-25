import unittest
from unittest.mock import patch

from PIL import Image

import menu_readback


class MenuReadback(unittest.TestCase):
    def setUp(self):
        self.left, self.right = (0.2, 0.4), (0.7, 0.4)
        self.faces = [(Image.new("L", (72, 16), 230), "", self.left),
                      (Image.new("L", (80, 16), 40), "", self.right)]

    def resolve(self, outputs, label="open file"):
        with patch.object(menu_readback, "stable_text", side_effect=outputs):
            return menu_readback.resolve(self.faces, label)

    def test_unique_and_complete(self):
        self.assertEqual(self.resolve(["open file", "close tab"]), self.left)
        self.assertIsNone(self.resolve(["open file", "open file"]))
        self.assertIsNone(self.resolve(["open file", None]))
        self.assertIsNone(self.resolve(["open file", "open fiie"]))

    def test_complete_contradictory_optical_reading_vetoes_the_target(self):
        self.faces[0] = (self.faces[0][0], "open fi|e", self.left)
        self.assertEqual(self.resolve(["open file", "close tab"]), self.left)
        self.faces[0] = (self.faces[0][0], "open pile", self.left)
        self.assertIsNone(self.resolve(["open file", "close tab"]))

    def test_rival_could_match_the_previous_reader(self):
        self.faces[1] = (self.faces[1][0], "open fi|e", self.right)
        self.assertIsNone(self.resolve(["open file", "close tab"]))

    def test_unavailable_engine_and_oversize_crop(self):
        self.assertIsNone(self.resolve([OSError("unavailable")]))
        self.faces[0] = (Image.new("L", (257, 20)), "", self.left)
        self.assertIsNone(self.resolve([]))
