import unittest
from PIL import Image, ImageDraw
from agent import blue_dashes, crossing_dashes, wave_crosses_pickup

class CrossingDashTests(unittest.TestCase):
    def test_two_pictures_agree_on_three_left_moving_marks(self):
        first = ((100, 20), (101, 37), (103, 51))
        second = ((82, 20), (83, 38), (85, 50))
        self.assertEqual(set(crossing_dashes(first, second)),
                         {(82, 20, -18, 0), (83, 38, -18, 1), (85, 50, -18, -1)})
        self.assertEqual(crossing_dashes(first, ()), ())
        self.assertEqual(crossing_dashes(first, first), ())

    def test_one_mark_and_opposing_displacements_are_insufficient(self):
        marks = ((82, 20), (83, 38), (85, 50))
        self.assertEqual(crossing_dashes(((100,20),), marks), ())
        both = tuple((x+d,y) for d in (-14,14) for x,y in marks)
        self.assertEqual(crossing_dashes(both, marks), ())

    def test_only_short_blue_marks_inside_the_game_field_count(self):
        red = Image.new('L',(200,125),38)
        blue = red.copy()
        draw = ImageDraw.Draw(blue)
        for x,y in ((100,20),(101,37),(103,51),(21,1),(22,118)):
            draw.line((x,y,x+2,y),fill=190)
        draw.line((37,40,37,52),fill=190)
        self.assertEqual(blue_dashes(red,blue),((101.,20.),(102.,37.),(104.,51.)))

    def test_a_crossing_defers_only_a_pickup_on_its_path(self):
        marks = ((151,21,-18,0),(151,36,-18,-2),(152,49,-17,-3))
        self.assertTrue(wave_crosses_pickup((55,20),(99,20),marks))
        self.assertFalse(wave_crosses_pickup((55,20),(20,20),marks))
        self.assertFalse(wave_crosses_pickup((55,20),(99,20),()))
        self.assertFalse(wave_crosses_pickup((55,20),(58,20),marks))
