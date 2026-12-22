import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image, ImageDraw

from agent import component_boxes
from line_board import LineBoard, choose, line_role, mark_selector, wins


class AssignedMarkTests(unittest.TestCase):
    def test_role_comes_from_the_players_assignment(self):
        control = 'select o then click a vacant cell'
        goal = 'you play as noughts against the computer. make three in a row or diagonal on a 3 × 3 board.'
        self.assertEqual(line_role(control, goal), 'O')
        for bad in (goal.replace('you play as', 'the computer plays as'), goal + ' you are x.',
                    goal.replace('make three', 'avoid making three'), goal.replace('3 × 3', '6 × 7')):
            self.assertIsNone(line_role(control, bad))
        self.assertIsNone(line_role('select x then click a vacant cell', goal))

    def test_second_player_can_force_at_least_a_draw_from_every_opening(self):
        def explore(board):
            self.assertFalse(wins(board, 'X'), board)
            if wins(board, 'O') or '.' not in board:
                return
            i = choose(board, 'O')
            self.assertIsNotNone(i)
            played = board[:i] + 'O' + board[i+1:]
            if wins(played, 'O'):
                return
            for j, cell in enumerate(played):
                if cell == '.':
                    explore(played[:j] + 'X' + played[j+1:])
        for i in range(9):
            explore('.' * i + 'X' + '.' * (8-i))

    def test_wrong_turn_finished_game_unknown_mark_and_illegal_board(self):
        for board in ('.........', 'X.O......', 'XXXOO....', 'XXO.O.OX.', 'XX.......', 'X....?...'):
            self.assertIsNone(choose(board, 'O'))
        self.assertIsNone(choose('X........', '?'))
        self.assertEqual(choose('XX.OO...X', 'O'), 5)

    @staticmethod
    def picker(mark, *, peer=True, duplicate=False):
        im = Image.new('RGB', (460, 235), '#1a2830')
        draw = ImageDraw.Draw(im)
        for y in ([60, 150] if duplicate else [60]):
            for x, side in ((120, 'X'), (273, 'O')):
                if side == mark:
                    draw.rounded_rectangle((x-76,y-24,x+76,y+24),radius=6,fill='#acc0cd')
                if side != mark and not peer:
                    continue
                ink = '#182830' if side == mark else '#adc2cf'
                if side == 'O':
                    draw.ellipse((x-10,y-10,x+10,y+10),outline=ink,width=3)
                else:
                    draw.line((x-9,y-9,x+9,y+9), fill=ink,width=3)
                    draw.line((x+9,y-9,x-9,y+9), fill=ink,width=3)
        return im

    def test_picker_reads_either_highlight_and_rejects_missing_or_duplicate_pair(self):
        for side in 'XO':
            reading = mark_selector(self.picker(side), component_boxes)
            self.assertIsNotNone(reading)
            selected, other = reading
            self.assertEqual(selected, side)
            self.assertAlmostEqual(other[0], (273 if side == 'X' else 120)/460, delta=.005)
            self.assertIsNone(mark_selector(self.picker(side, peer=False), component_boxes))
            self.assertIsNone(mark_selector(self.picker(side, duplicate=True), component_boxes))

    def test_acknowledged_picker_click_needs_changed_highlight_before_start(self):
        board = LineBoard(mark='O', selector_boxes=component_boxes)
        obs = SimpleNamespace(image=b'initial', info={'width':460,'height':235}, last_action={})
        thumb = lambda data, width: self.picker('O' if data == b'selected O' else 'X')
        locate = lambda im, word: (.52,.9) if word == 'new game (vs cpu)' else None
        decide = lambda: board.decide(obs,thumb,locate,lambda image: [])
        self.assertEqual(decide()[0], 'skip')
        kind, point = decide()
        self.assertEqual(kind, 'click')
        self.assertAlmostEqual(point['x'],273,delta=2)
        obs.last_action = {'tool':'click','ok':True}
        self.assertEqual(decide()[0], 'skip')
        self.assertFalse(board.started)
        obs.image = b'selected O'
        self.assertEqual(decide(), ('click', {'x':239,'y':212}))
        self.assertTrue(board.started)

    def test_fresh_round_accepts_an_observed_computer_opening_without_an_empty_frame(self):
        board = LineBoard(True, mark='O')
        cells = tuple((10+30*(i%3),10+30*(i//3)) for i in range(9))
        obs = SimpleNamespace(image=b'new', info={'width':100,'height':100},last_action={})
        board.started = board.waiting_for_new_board = True
        board.selected = 4
        with patch('line_board.read_board', return_value=('X........',cells)):
            for _ in range(2):
                result=board.decide(obs,lambda jpeg,width: Image.new('RGB',(100,100)),None,None)
        self.assertEqual(result,('click',{'x':40,'y':40}))
        self.assertFalse(board.waiting_for_new_board)


if __name__ == '__main__':
    unittest.main()
