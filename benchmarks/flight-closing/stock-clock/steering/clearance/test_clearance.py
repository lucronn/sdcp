import unittest

from PIL import Image, ImageDraw

from agent import flight_clearance_turn, flight_nearby_marks, flight_sector_clearance


class ClearanceTest(unittest.TestCase):
    def test_reverse_when_approaching_and_the_other_way_is_clear(self):
        self.assertEqual(flight_clearance_turn([(0, -30)], [(0, -20)], (50, 50), ("w",), (200, 125)), ("s",))
        self.assertEqual(
            flight_clearance_turn([(-25, -25)], [(-15, -15)], (50, 50), ("a", "w"), (200, 125)), ("d", "s")
        )

    def test_preserve_movement_with_missing_or_conflicting_evidence(self):
        for previous, current, ship in [
            (None, [(0, -20)], (50, 50)),
            ([(0, -22)], [(0, -20)], (50, 50)),
            ([(0, -32)], [(0, -20), (0, 24)], (50, 50)),
            ([(0, -32)], [(0, -20)], (50, 103)),
        ]:
            with self.subTest(previous=previous, current=current, ship=ship):
                self.assertEqual(flight_clearance_turn(previous, current, ship, ("w",), (200, 125)), ("w",))

    def test_sector_rotates_with_the_proposed_movement(self):
        marks = [(-2, 17), (24, 0), (0, -11)]
        self.assertEqual(flight_sector_clearance(marks, 1, 0), 24)
        self.assertEqual(flight_sector_clearance(marks, 0, -1), 11)
        self.assertEqual(flight_sector_clearance(marks, -1, 0), 40)

    def test_crop_respects_the_hud_and_uses_ship_relative_coordinates(self):
        blank = Image.new("L", (200, 125))
        wings = blank.copy()
        d = ImageDraw.Draw(wings)
        d.rectangle((17, 1, 20, 3), fill=255)
        d.rectangle((25, 11, 28, 12), fill=255)
        blue = blank.copy()
        ImageDraw.Draw(blue).rectangle((31, 20, 34, 21), fill=255)
        marks = flight_nearby_marks(blank, wings, blue, (20, 10))
        self.assertEqual(set(marks), {(6.5, 1.5), (12.5, 10.5)})


if __name__ == "__main__":
    unittest.main()
