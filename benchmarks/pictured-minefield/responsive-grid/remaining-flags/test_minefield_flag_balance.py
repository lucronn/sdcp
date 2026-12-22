"""The printed balance can constrain reveals only with matching visible evidence."""
import unittest

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import minefield as field


class BalanceTests(unittest.TestCase):
    def print_count(self, text, extra=None, crop=None):
        canvas = Image.new("L", (520, 150), 224)
        draw = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype("DejaVuSansMono.ttf", 20)
        except OSError:
            font = ImageFont.truetype("Menlo.ttc", 20)
        draw.text((18, 68), text, font=font, fill=12)
        if extra:
            draw.text((270, 68), extra, font=font, fill=12)
        gray = np.asarray(canvas, dtype=np.int16)
        return field.flag_balance(gray[:, :crop], field.Grid((0,40,80), (20,60)))

    def player(self, grid, total, balance, flags=(), credits=3):
        player = field.Minefield()
        player.grid = grid
        player.flag_total = total
        player.balance = balance
        player.flags = player.confirmed_flags = frozenset(flags)
        player.button = (False, 21, 80)
        player.help = (credits, 90, 80)
        return player

    def test_decimal_values_and_zero(self):
        for n in (0, 1, 7, 12, 28, 93):
            with self.subTest(value=n):
                self.assertEqual(self.print_count("Flags left: " + str(n)), n)

    def test_a_missing_or_wrong_label_cannot_supply_a_balance(self):
        for text in ("12", "Moves left: 12", "Flags lost: 12", "Flags left? 12"):
            self.assertIsNone(self.print_count(text), text)

    def test_ambiguous_incomplete_and_malformed_prints(self):
        self.assertIsNone(self.print_count("Flags left: 12", "Flags left: 7"))
        self.assertIsNone(self.print_count("Flags left: -1"))
        self.assertIsNone(self.print_count("Flags left: 012"))
        self.assertIsNone(self.print_count("Flags left: 12", crop=170))

    def test_only_a_known_balance_and_visible_normal_mode_release_a_square(self):
        grid = field.Grid((0,20,40), (0,20,40))
        board = (field.COVERED, field.COVERED, 1, 1)
        player = self.player(grid, 1, 0, [0])
        self.assertEqual(player.reconcile_counter(board, 10), ("click", {"x":30,"y":10}))
        for balance in (None, 1):
            player.balance = balance
            self.assertEqual(player.reconcile_counter(board, 20), ("skip", {}))
        player.balance = 0
        player.button = (True,21,80)
        self.assertEqual(player.reconcile_counter(board, 20), ("skip", {}))

    def test_marks_need_both_a_saturating_clue_and_enough_visible_hints(self):
        grid = field.Grid(tuple(range(0,101,20)), (0,20,40))
        player = self.player(grid, 4, 4, credits=1)
        covered = field.COVERED
        board = (3, covered, covered, covered, covered, covered, covered, 0, 0, 0)
        self.assertEqual(player.reconcile_counter(board, 10), ("click", {"x":21, "y":80}))
        self.assertEqual(player.mark_subset, {1,5,6})
        player = self.player(grid, 4, 4, credits=0)
        self.assertEqual(player.reconcile_counter(board, 10), ("skip", {}))

    def test_hint_request_when_confirmed_marks_leave_only_the_hint_budget(self):
        player = self.player(field.Grid((0,20,40), (0,20,40)), 2, 1, [1], credits=1)
        board = (1, field.COVERED, field.COVERED, field.COVERED)
        self.assertEqual(player.reconcile_counter(board, 10), ("click", {"x":90,"y":80}))
        self.assertEqual((player.spent_from, player.sent_frame), (1,10))

    def test_missing_counter_or_unconfirmed_marker_stalls_an_active_mark(self):
        player = self.player(field.Grid((0,20,40), (0,20,40)), 2, 2)
        board = (1, field.COVERED, 1, field.COVERED)
        self.assertEqual(player.reconcile_counter(board, 10), ("click", {"x":21,"y":80}))
        player.button = (True,21,80)
        player.balance = None
        self.assertEqual(player.mark(board, 12), ("skip", {}))
        player.balance = 2
        self.assertEqual(player.mark(board, 13), ("click", {"x":30,"y":10}))
        self.assertEqual(player.mark(board, 14), ("skip", {}))
