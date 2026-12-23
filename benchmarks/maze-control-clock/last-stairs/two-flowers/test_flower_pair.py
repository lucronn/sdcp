"""Use tiny visible boards to test the final stair decision."""
import unittest


class FlowerPairTests(unittest.TestCase):
    def setUp(self):
        self.cells = ['#'] * 600
        self.cells[301:307] = '@.f..f'
        self.cells[331] = '>'
        self.hud = dict(floor=18, nutrients=26, battery=7, score=468)

    def choice(self, seconds=2.2):
        from agent import deadline_stair_step
        info = dict(remaining_s=seconds, fps=20, grid_frames=4)
        return deadline_stair_step(info, self.cells, 301, 331, self.hud, 'ArrowRight')

    def test_exact_time_for_fifth_square(self):
        self.assertEqual(self.choice(), 'ArrowRight')
        self.assertEqual(self.choice(2), 'ArrowDown')

    def test_last_charge_and_equal_rewards(self):
        self.hud['battery'] = 5
        self.assertEqual(self.choice(), 'ArrowDown')
        self.hud.update(battery=6, nutrients=36, score=648)
        self.assertEqual(self.choice(), 'ArrowDown')

    def test_obstruction_one_flower_and_missing_score(self):
        self.cells[304] = '#'
        self.assertEqual(self.choice(), 'ArrowDown')
        self.cells[304] = self.cells[306] = '.'
        self.assertEqual(self.choice(), 'ArrowDown')
        self.cells[306] = 'f'
        self.hud['score'] = None
        self.assertEqual(self.choice(), 'ArrowRight')

    def test_exit_and_row_edge_end_the_line(self):
        from agent import dungeon_passages, two_flowers_ahead
        cells = ['.'] * 600
        cells[58:62] = 'f>f.'
        passages = dungeon_passages(tuple(c == '#' for c in cells))
        self.assertFalse(two_flowers_ahead(cells, passages, 57, 'ArrowRight', 20, 100, 4))
        cells[59] = '.'
        self.assertFalse(two_flowers_ahead(cells, passages, 57, 'ArrowRight', 20, 100, 4))
        cells[61:64] = 'f>f'
        self.assertFalse(two_flowers_ahead(cells, passages, 60, 'ArrowRight', 20, 100, 4))
