import unittest

from agent import UncoveredOpening


def picture(player=40, walls=(), battery=400):
    cells = ['.'] * 600
    cells[120] = '>'
    cells[200] = 'f'
    if battery is not None:
        cells[battery] = 'b'
    for cell in walls:
        cells[cell] = '#'
    cells[player] = '@'
    return ''.join(cells)


def hud(charge, food=2):
    return {'floor': 4, 'battery': charge, 'nutrients': food, 'score': 4 * food}


class OpeningEvidence(unittest.TestCase):
    def setUp(self):
        self.room = UncoveredOpening((4, picture()), 120, 4)
        self.first = picture(41, (90,))
        self.second = picture(42, (90,))

    def test_two_paid_states_and_terminal_terrain(self):
        self.assertTrue(self.room.observe(self.first, hud(17), 124))
        self.assertTrue(self.room.observe(self.first, hud(17), 128))
        self.assertIsNone(self.room.depleted_key(self.first))
        self.assertTrue(self.room.observe(self.second, hud(16), 132))
        self.assertEqual(self.room.depleted_key(picture(45, (90,), battery=None)), (4, picture(walls=(90,))))
        self.assertIsNone(self.room.depleted_key(picture(45, (91,))))
        self.assertIsNone(self.room.depleted_key(self.second.replace('>', '.')))

    def test_only_one_distant_new_wall(self):
        for cells in (picture(41, (42,)), picture(41, (89, 90)), picture(41, (90,), battery=401)):
            with self.subTest(cells=cells):
                room = UncoveredOpening((4, picture()), 120, 4)
                self.assertFalse(room.observe(cells, hud(17), 124))

    def test_flicker_expiry_and_inconsistent_movement(self):
        self.assertFalse(self.room.observe(self.first, hud(17), 156))
        for cells, counters in ((picture(42), hud(16)), (self.second, hud(17)),
                                 (self.second, hud(16, 3)), (picture(73, (90,)), hud(16))):
            with self.subTest(cells=cells, counters=counters):
                room = UncoveredOpening((4, picture()), 120, 4)
                self.assertTrue(room.observe(self.first, hud(17), 124))
                self.assertFalse(room.observe(cells, counters, 128))

    def test_confirmed_wall_cannot_reopen(self):
        self.assertTrue(self.room.observe(self.first, hud(17), 124))
        self.assertTrue(self.room.observe(self.second, hud(16), 128))
        self.assertFalse(self.room.observe(picture(45), hud(8), 148))
