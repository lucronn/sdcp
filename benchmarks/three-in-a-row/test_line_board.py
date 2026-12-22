import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw

from line_board import LineBoard, choose, line_rules, read_mark, wins


class LineBoardTests(unittest.TestCase):
    def test_wins_before_blocking_and_stops_at_finished_or_illegal_boards(self):
        self.assertEqual(choose("XX.OO...."), 2)
        self.assertEqual(choose("OO..X...X"), 2)
        for board in ("XXXOO...O", "O........", "X........", "XXXOOO...", ".........?"):
            self.assertIsNone(choose(board))

    def test_cannot_lose_against_any_reply(self):
        def walk(board):
            i = choose(board)
            self.assertFalse(wins(board, 'O'))
            if i is None:
                self.assertTrue(wins(board, 'X') or '.' not in board)
                return
            placed = board[:i] + 'X' + board[i+1:]
            if wins(placed, 'X') or '.' not in placed:
                return
            for j, mark in enumerate(placed):
                if mark == '.':
                    walk(placed[:j] + 'O' + placed[j+1:])
        walk('.' * 9)

    def test_centered_circle_cross_blank_and_ambiguous_mark(self):
        image = Image.new('RGB', (90, 90), '#182830')
        draw = ImageDraw.Draw(image)
        self.assertEqual(read_mark(image, 45, 45, 75), '.')
        draw.ellipse((28, 28, 62, 62), outline='#FFB732', width=4)
        self.assertEqual(read_mark(image, 45, 45, 75), 'O')
        image.paste('#182830', (0, 0, 90, 90))
        draw.line((31, 31, 59, 59), fill='#44CEC8', width=4)
        draw.line((31, 59, 59, 31), fill='#44CEC8', width=4)
        self.assertEqual(read_mark(image, 45, 45, 75), 'X')
        image.paste('#182830', (0, 0, 90, 90))
        draw.rectangle((31, 24, 58, 30), fill='white')
        self.assertEqual(read_mark(image, 45, 45, 75), '?')

    def test_unknown_brief_and_refused_click_do_not_play(self):
        self.assertFalse(line_rules('click a square', 'make groups of three'))
        actor = LineBoard()
        actor.awaiting = True
        obs = SimpleNamespace(last_action=dict(tool='click', ok=False))
        self.assertEqual(actor.decide(obs, None, None, None), ('skip', {}))
