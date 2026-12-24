import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw

from column_game import ColumnGame, choose_column, column_rules, won


class ColumnGameTests(unittest.TestCase):
    def test_rules(self):
        goal = "Connect four of your discs horizontally, vertically or diagonally."
        controls = "Click a column to drop a disc. You move first."
        self.assertTrue(column_rules(controls, goal))
        self.assertFalse(
            column_rules("Click a column to drop a disc. You play second.", goal)
        )
        self.assertFalse(
            column_rules(controls, "Avoid connecting four of your discs diagonally.")
        )
        self.assertFalse(column_rules("Click an empty square", goal))

    def test_play_a_win_or_block(self):
        three = (1 << 0) | (1 << 7) | (1 << 14)
        self.assertEqual(choose_column(three, 0), 3)
        self.assertEqual(choose_column(0, three), 3)
        self.assertEqual(choose_column(7, 3 << 7), 0)
        self.assertIsNone(choose_column(15, 0))

    def test_four_directions_and_no_row_wrap(self):
        for step in (1, 6, 7, 8):
            self.assertTrue(won(sum(1 << (4 + n * step) for n in range(4))))
        self.assertFalse(won(sum(1 << n for n in (4, 5, 7, 8))))

    def test_waits_for_the_opponent_and_a_legal_board(self):
        im = Image.new("RGB", (600, 440), "white")
        d = ImageDraw.Draw(im)
        for k in range(8):
            d.line((80 + k * 45, 70, 80 + k * 45, 340), fill="black", width=2)
        for k in range(7):
            d.line((80, 70 + k * 45, 395, 70 + k * 45), fill="black", width=2)
        player = ColumnGame()
        obs = SimpleNamespace(
            elapsed_s=0.2, image=b"", info={"width": 600, "height": 440}
        )

        def act():
            obs.elapsed_s += 0.2
            return player.decide(obs, lambda *_: im, lambda *_: [])

        tool, point = act()
        self.assertEqual(tool, "click")
        self.assertEqual(act(), ("skip", {}))
        x, y = point["x"], point["y"]
        d.ellipse((x - 12, y - 12, x + 12, y + 12), fill="black")
        self.assertEqual(act(), ("skip", {}))
        d.ellipse((92, 260, 115, 280), fill="red")
        self.assertEqual(act(), ("skip", {}))
        d.rectangle((92, 260, 115, 280), fill="white")
        d.ellipse((92, 307, 115, 330), fill="red")
        self.assertEqual(act()[0], "click")
        self.assertEqual(act(), ("skip", {}))
