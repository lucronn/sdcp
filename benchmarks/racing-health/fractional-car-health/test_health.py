"""Run with the built contestant and the organizer kit on PYTHONPATH."""

import unittest
from PIL import Image
from agent import fractional_car_health


class CarHealthTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGB", (32, 32), (0, 0, 0))
        self.image.paste((20, 55, 100), (0, 15, 32, 16))
        self.image.paste((40, 110, 200), (0, 16, 32, 32))
        self.hazards = Image.new("L", self.image.size)
        self.car = (15, 15, 6 / 13)

    def test_count_the_blended_row(self):
        x, y, fill = fractional_car_health(self.image, self.car, self.hazards)
        self.assertEqual((x, y), self.car[:2])
        self.assertAlmostEqual(fill, 0.5)

    def test_preserve_unreadable_or_complete_car(self):
        for car in (None, (15, 15, 0), (15, 15, 1), (3, 15, 0.4), (15, 29, 0.6)):
            with self.subTest(car=car):
                self.assertIs(fractional_car_health(self.image, car, self.hazards), car)
        self.hazards.putpixel((13, 15), 255)
        self.assertIs(
            fractional_car_health(self.image, self.car, self.hazards), self.car
        )
        self.hazards.putpixel((13, 15), 0)
        for xy, value in [((15, 9), (80, 80, 80)), ((15, 21), (60, 90, 140))]:
            with self.subTest(xy=xy):
                changed = self.image.copy()
                changed.putpixel(xy, value)
                self.assertIs(
                    fractional_car_health(changed, self.car, self.hazards), self.car
                )


if __name__ == "__main__":
    unittest.main()
