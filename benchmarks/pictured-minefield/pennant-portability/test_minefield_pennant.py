"""Near-edge markers require matching visible artwork within the tile face."""

import unittest
from PIL import Image, ImageDraw
from minefield import Grid, COVERED, visible_flags


class PennantTest(unittest.TestCase):
    def setUp(self):
        self.grid = Grid((5,53,101), (5,53))
        self.button = (False, 25, 78)
        self.picture = Image.new("RGB", (115,100), "#dad4c0")
        self.draw = ImageDraw.Draw(self.picture)

    def triangle(self, x, y):
        self.draw.polygon([(x,y), (x+17,y+4), (x,y+12)], fill="red")

    def read(self, button):
        return visible_flags(self.grid, self.picture, (COVERED,COVERED), button)

    def test_same_symbol_is_accepted_only_with_reference(self):
        self.triangle(15,10)
        self.triangle(16,72)
        self.assertEqual(self.read(None), set())
        self.assertEqual(self.read(self.button), {0})

    def test_near_edge_shape_or_boundary_contact_cannot_stand_in_for_a_flag(self):
        self.triangle(15,10)
        self.draw.rectangle((16,72,33,84), fill="red")
        self.assertEqual(self.read(self.button), set())
        self.draw.rectangle((0,58,80,99), fill="#dad4c0")
        self.triangle(16,72)
        self.triangle(65,6)
        self.assertEqual(self.read(self.button), {0})
