import unittest
from column_game import choose_column


class EarlierBoardTests(unittest.TestCase):
    board=('XXXO','X','OOXOO','XOXOX','O','','')

    def choose(self,columns):
        sides=[sum(1<<(c*7+r) for c,stack in enumerate(columns)
                   for r,value in enumerate(stack) if value==who) for who in 'XO']
        return choose_column(*sides)

    def test_only_winning_column_from_the_sixteen_pictured_discs(self):
        self.assertEqual(self.choose(self.board),4)

    def test_same_tactic_on_the_reflected_board(self):
        self.assertEqual(self.choose(self.board[::-1]),2)
