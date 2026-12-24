import unittest

from column_game import choose_column, limited_column, proven_column


def position(columns):
    return tuple(sum(1 << (7*c+r) for c,col in enumerate(columns)
                     for r,stone in enumerate(col) if stone==side) for side in 'XO')


class DiscSearchTests(unittest.TestCase):
    win = ('OXOXOO','XOO','XOXOXO','XXXOXX','OXO','OOOXOX','XX')
    save_draw = ('OXOXXX','OXOXX','XXXOXO','OO','OOOX','XOX','OXOO')

    def test_finds_one_of_two_forced_wins(self):
        board = position(self.win)
        self.assertEqual(limited_column(*board),4)
        self.assertIn(choose_column(*board), (1,6))

    def test_only_column_avoids_defeat(self):
        board = position(self.save_draw)
        self.assertEqual(limited_column(*board),5)
        self.assertEqual(choose_column(*board),6)

    def test_budget_falls_back_before_an_unproven_change(self):
        for columns in (self.win, self.save_draw):
            board = position(columns)
            preferred = limited_column(*board)
            self.assertEqual(proven_column(*board,preferred,budget=0),preferred)

    def test_preserves_an_already_proven_winning_move(self):
        self.assertEqual(proven_column(*position(self.win),6),6)
