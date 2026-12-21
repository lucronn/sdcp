import unittest

from agent import bank_retry_stairs


def chase(hall, charge, direction='ArrowRight'):
    cells = list('#' * 600)
    cells[61:61 + len(hall)] = hall
    return bank_retry_stairs(cells, cells.index('@'), cells.index('>'), charge, direction)


class LastChaseExit(unittest.TestCase):
    def test_last_return_exits_when_the_battery_is_one_step_too_far(self):
        self.assertEqual(chase('>@..b', 2), 'ArrowLeft')
        self.assertEqual(chase('>@..b', 3), 'ArrowRight')
        self.assertEqual(chase('>@...b', 3), 'ArrowLeft')

    def test_bound_includes_the_first_flower_movement(self):
        self.assertEqual(chase('>@...f', 2), 'ArrowRight')
        self.assertEqual(chase('>@....f', 2), 'ArrowLeft')
        self.assertEqual(chase('>@.....f', 3), 'ArrowRight')
        self.assertEqual(chase('>@......f', 3), 'ArrowLeft')

    def test_preserves_pickups_incomplete_rooms_and_other_budgets(self):
        for hall in ('>@f', '>@b', '>@.', '>@..?'):
            with self.subTest(hall=hall):
                if hall == '>@.':
                    self.assertEqual(chase(hall, 2, 'ArrowUp'), 'ArrowUp')
                else:
                    self.assertEqual(chase(hall, 2), 'ArrowRight')
        for charge in (1, 4, 8):
            self.assertEqual(chase('>@...', charge), 'ArrowRight')
        self.assertEqual(chase('>.@...', 2), 'ArrowRight')
        self.assertEqual(chase('>@...', 3, 'ArrowLeft'), 'ArrowLeft')

    def test_stairs_cannot_be_used_as_a_shortcut_to_a_flower(self):
        self.assertEqual(chase('f>@..', 2), 'ArrowLeft')
