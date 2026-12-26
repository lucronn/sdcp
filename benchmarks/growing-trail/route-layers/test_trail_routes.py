import unittest

from growing_trail import route


class FoodRoutes(unittest.TestCase):
    def test_straight_breaks_a_tie(self):
        self.assertEqual(route((2, 2), 0, {(2, 2)}, (3, 3), (6, 5), False), 0)

    def test_clockwise_breaks_a_tie_around_the_body(self):
        body = {(2, 2), (3, 2)}
        self.assertEqual(route((2, 2), 0, body, (4, 2), (6, 5), False), 1)

    def test_row_end_and_next_row_start_are_not_neighbors(self):
        body = {(4, 1), (4, 0), (4, 2)}
        self.assertIsNone(route((4, 1), 0, body, (0, 2), (5, 4), False))
        self.assertEqual(route((4, 1), 0, body, (0, 2), (5, 4), True), 0)

    def test_wrapped_vertical_and_unreachable_food(self):
        self.assertEqual(route((1, 0), 3, {(1, 0)}, (1, 4), (3, 5), True), 3)
        self.assertIsNone(route((1, 0), 3, {(1, 0), (1, 4)}, (1, 4), (3, 5), True))
