import unittest

import test_shared_flower_arrow as shared


class PicturedLanding(unittest.TestCase):
    remote = 450

    def fixture(self):
        game = shared.SharedFlowerArrow()
        game.setUp()
        game.cells[self.remote] = '.'
        return game

    def walk(self):
        game = self.fixture()
        game.intermediate(4)
        game.cells[game.player+1] = '.'
        game.cells[game.player+2] = '@'
        return game

    def test_pictured_walk_with_remote_obstruction(self):
        game = self.walk()
        game.cells[self.remote] = '#'
        self.assertIsNone(game.observe(56, 38))
        self.assertEqual(game.nav.corridor_retry, -1)
        self.assertIsNone(game.nav.harvest_order)

    def test_pictured_pickup_with_lingering_glyph(self):
        game = self.fixture()
        game.intermediate(2)
        game.nav.last_move = 2.4
        game.cells[self.remote] = '#'
        self.assertIsNone(game.observe(56, 49, 2))
        self.assertEqual(game.nav.harvest_order, (game.player+1, game.player+2, 1, 1, 2.4))

    def test_pickup_with_cleared_glyph(self):
        game = self.fixture()
        game.intermediate(2)
        game.cells[game.player+2] = '.'
        self.assertIsNone(game.observe(56, 49, 2))
        self.assertIsNone(game.nav.harvest_order)

    def test_local_obstruction_or_new_passage_stops(self):
        for tile, value in ((self.remote+1, '.'), (self.remote, '?'), (self.remote, '>'),
                            (self.remote, '@'), (self.remote, 'b')):
            with self.subTest(tile=tile, value=value):
                game = self.walk()
                game.cells[tile] = value
                self.assertEqual(game.observe(56, 38), 'skip')
        for offset in (-1, 0, 3, 4):
            with self.subTest(offset=offset):
                game = self.walk()
                game.cells[game.player+offset] = '#'
                self.assertEqual(game.observe(56, 38), 'skip')

    def test_earlier_observations_still_require_the_whole_board(self):
        for age in (4, 8):
            game = self.fixture()
            game.nav.corridor = game.plan()
            if age == 8:
                self.assertEqual(game.observe(48, 40), 'ArrowRight')
                game.cells[game.player:game.player+2] = ['.', '@']
            game.cells[self.remote] = '#'
            self.assertEqual(game.observe(44+age, 40 if age == 4 else 39), 'skip')

    def test_receipt_counter_position_and_viewport_remain_binding(self):
        for change in ('receipt', 'charge', 'nutrients', 'position', 'viewport', 'exit'):
            with self.subTest(change=change):
                game = self.walk()
                game.cells[self.remote] = '#'
                if change == 'position':
                    game.cells[game.player+1:game.player+3] = ['@', '.']
                if change == 'viewport':
                    game.info['width'] -= 1
                if change == 'exit':
                    game.cells[game.player+7] = '.'
                    game.cells[self.remote+1] = '>'
                receipt = {'run_frame': 52} if change == 'receipt' else {}
                result = game.observe(56, 37 if change == 'charge' else 38,
                                      2 if change == 'nutrients' else 1, **receipt)
                self.assertEqual(result, 'skip')
                self.assertGreater(game.nav.corridor_retry, 56)
