import unittest
from unittest.mock import Mock
from PIL import Image

from agent import (coalesce_slides, line_outcomes, ordered_board, ordered_face_grids,
                   ordered_route, plan_line_clicks)


class RectangularTileTests(unittest.TestCase):
    def test_face_lattice_uses_both_dimensions_and_excludes_partial_boards(self):
        for cols, rows in ((3, 4), (4, 3), (3, 3), (4, 4)):
            xs = tuple(45 + i*48 for i in range(cols))
            ys = tuple(75 + i*48 for i in range(rows))
            faces = [(x, y, 45) for y in ys for x in xs][:-1]
            self.assertEqual(ordered_face_grids(faces), [(xs, ys)])
        too_wide = [(x, y, 45) for y in range(75, 250, 48) for x in range(45, 270, 48)]
        self.assertEqual(ordered_face_grids(too_wide), [])

    def test_rectangular_read_requires_each_digit_and_a_blank(self):
        image = Image.new("RGB", (250, 300))
        grid = ((50, 100, 150), (50, 100, 150, 200))
        complete = [*range(1, 12), 0]
        self.assertEqual(ordered_board(image, grid, Mock(side_effect=complete)), tuple(complete))
        for bad in (12, None, 11):
            self.assertIsNone(ordered_board(image, grid, Mock(side_effect=[*complete[:-1], bad])))

    def test_rectangular_route_reaches_the_goal_with_legal_keys_and_line_clicks(self):
        for cols, start in ((3, (8,5,9,1,3,7,4,11,0,10,6,2)),
                            (4, (1,2,3,4,5,0,7,8,9,6,10,11))):
            goal = tuple(range(1, len(start))) + (0,)
            state = list(start)
            moves = ordered_route(start, cols)
            self.assertTrue(moves)
            for cell in moves:
                blank = state.index(0)
                self.assertEqual(abs(blank // cols - cell // cols) + abs(blank % cols - cell % cols), 1)
                state[blank], state[cell] = state[cell], 0
            self.assertEqual(tuple(state), goal)
            current = start
            for cell in plan_line_clicks(start, cols, coalesce_slides(start, moves)):
                current = dict(line_outcomes(current, cols))[cell]
            self.assertEqual(current, goal)
            impossible = (goal[1], goal[0], *goal[2:])
            self.assertIsNone(ordered_route(impossible, cols))
