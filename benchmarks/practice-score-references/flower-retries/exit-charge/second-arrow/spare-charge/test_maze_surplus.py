import unittest

from agent import CrossingRoutes


class SurplusTests(unittest.TestCase):
    def setUp(self):
        self.routes = CrossingRoutes()
        self.route = ((frozenset(), 'ArrowUp', -1),)
        self.routes.follow = self.route
        self.routes.rooms['saved'] = [self.route]
        self.routes.steps = []
        self.board = list('#' * 600)
        self.board[30:35] = list('.@..>')

    def choose(self, charge, key, reserve, stairs=34):
        return self.routes.key_for_move(self.board, 31, stairs, charge, key, reserve)

    def test_fixed_first_move_includes_its_cost_and_leaves_the_boundary_margin(self):
        # A left turn then the four squares to the stairs costs five. Direct right costs three.
        self.assertEqual(self.choose(20, 'ArrowLeft', 6), 'ArrowUp')
        self.assertIsNone(self.choose(21, 'ArrowLeft', 6))
        self.assertIsNone(self.routes.key())
        self.assertEqual(self.routes.rooms['saved'], [self.route])

    def test_battery_is_capped_and_cannot_be_counted_twice(self):
        self.board[32] = 'b'
        self.assertEqual(self.choose(49, 'ArrowRight', 38), 'ArrowUp')
        self.assertIsNone(self.choose(49, 'ArrowRight', 37))

    def test_stairs_use_the_actual_landing_charge(self):
        self.board[32], self.board[34] = '>', '.'
        self.assertEqual(self.choose(19, 'ArrowRight', 9, 32), 'ArrowUp')
        self.assertIsNone(self.choose(20, 'ArrowRight', 9, 32))

    def test_unconfirmed_cells_or_another_flower_plan_keep_the_crossing(self):
        for cell in ('f', '#', '?'):
            self.board[32] = cell
            self.assertEqual(self.choose(49, 'ArrowRight', 1), 'ArrowUp')
        self.assertEqual(self.choose(49, None, 1), 'ArrowUp')
        self.assertEqual(self.choose(49, 'ArrowLeft', None), 'ArrowUp')
