import unittest
from types import SimpleNamespace

from agent import DungeonNavigator, dungeon_flower_pair


class SharedFlowerArrow(unittest.TestCase):
    def setUp(self):
        self.player = 30 * 8 + 4
        self.cells = ['#'] * 600
        for i in range(self.player - 1, self.player + 8):
            self.cells[i] = '.'
        self.cells[self.player] = '@'
        self.cells[self.player + 3] = 'f'
        self.cells[self.player + 7] = '>'
        self.info = dict(fps=20, grid_frames=4, width=1600, height=1000, remaining_s=10.)
        self.state = (1, self.player, 1, 40)
        self.nav = DungeonNavigator()

    def plan(self):
        return dungeon_flower_pair(SimpleNamespace(info=self.info, frame=44), self.cells,
                                   self.state, 'ArrowRight')

    def observe(self, frame, charge, food=1, **overrides):
        receipt = dict(frame=frame, received_frame=frame-3, run_frame=frame-3, ok=True,
                       tool='skip' if frame == 56 else 'press_key')
        receipt.update(overrides)
        obs = SimpleNamespace(frame=frame, info=self.info, last_action=receipt)
        return self.nav.flower_action(obs, self.cells, dict(floor=1, nutrients=food, score=food, battery=charge))

    def intermediate(self, drift):
        self.nav.corridor = self.plan()
        self.assertEqual(self.observe(48, 40), 'ArrowRight')
        self.cells[self.player] = '.'
        self.cells[self.player+1] = '@'
        self.cells[self.player+3] = '.'
        self.cells[self.player+drift] = 'f'
        self.assertEqual(self.observe(52, 39), 'skip')

    def test_walk(self):
        self.intermediate(4)
        self.cells[self.player+1] = '.'
        self.cells[self.player+2] = '@'
        self.assertIsNone(self.observe(56, 38))
        self.assertIsNone(self.nav.corridor)
        self.assertEqual(self.nav.corridor_retry, -1)

    def test_harvest(self):
        self.intermediate(2)
        self.cells[self.player+2] = '.'
        self.assertIsNone(self.observe(56, 49, 2))
        self.assertIsNone(self.nav.corridor)

    def test_wrong_debit(self):
        self.intermediate(2)
        self.assertEqual(self.observe(56, 48, 2), 'skip')
        self.assertIsNone(self.nav.corridor)
        self.assertGreater(self.nav.corridor_retry, 56)

    def test_bad_receipts(self):
        for changes in (dict(dropped=True), dict(run_frame=44), dict(replaced=True), dict(ok=False)):
            self.nav.corridor = self.plan()
            self.assertEqual(self.observe(48, 40, **changes), 'skip')
            self.assertIsNone(self.nav.corridor)

    def test_changed_first_picture(self):
        self.nav.corridor = self.plan()
        self.cells[self.player+3:self.player+5] = ['.', 'f']
        self.assertEqual(self.observe(48, 40), 'skip')
        self.assertIsNone(self.nav.corridor)

    def test_unrecognized_board_or_short_clock(self):
        self.cells[30] = '?'
        self.assertIsNone(self.plan())
        self.cells[30] = '#'
        self.info['remaining_s'] = .6
        self.assertIsNone(self.plan())

    def test_other_flower(self):
        self.cells[self.player+5] = 'f'
        self.assertIsNone(self.plan())

    def test_tied_shortest_paths(self):
        for i in range(self.player + 31, self.player + 34):
            self.cells[i] = '.'
        self.assertIsNone(self.plan())

    def test_unexpected_drift(self):
        self.nav.corridor = self.plan()
        self.assertEqual(self.observe(48, 40), 'ArrowRight')
        self.cells[self.player:self.player+2] = ['.', '@']
        self.cells[self.player+3] = '.'
        self.cells[self.player+6] = 'f'
        self.assertEqual(self.observe(52, 39), 'skip')
        self.assertIsNone(self.nav.corridor)
