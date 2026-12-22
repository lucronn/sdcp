"""Conservative input and picture reconciliation for the printed help counter."""

import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

import minefield as field


class HelpTest(unittest.TestCase):
    def test_confirmed_flags_change_clue_but_never_become_click_targets(self):
        covered = field.COVERED
        board = (2, covered, covered, covered)
        self.assertEqual(field.forced_squares(board, 2, {1, 2}), ({3}, {1, 2}))
        self.assertFalse(field.forced_squares(board, 2, {1})[0])
        self.assertEqual(field.forced_squares(board, 2, {1, 2, 3}), (set(), set()))
        self.assertEqual(field.forced_squares(board, 2, {0}), (set(), set()))

    def create(self):
        player = field.Minefield()
        player.grid = field.Grid((1, 21, 41), (1, 21, 41))
        player.size = (64, 64)
        player.opened = True
        player.board = (2,) + (field.COVERED,) * 3
        return player

    def step(self, player, frame, balance, flags=(), ack=None):
        data = BytesIO()
        Image.new("RGB", (64, 64), (frame, 120, 120)).save(data, "PNG")
        packet = SimpleNamespace(image=data.getvalue(), info={"width":64, "height":64},
                                 last_action=ack or {}, frame=frame)
        control = (balance, 43, 52) if balance is not None else None
        with (patch.object(field, "read_cells", return_value=player.board),
              patch.object(field, "help_control", return_value=control),
              patch.object(field, "visible_flags", return_value=frozenset(flags))):
            return player.decide(packet, None)

    def test_each_help_press_needs_a_receipt_one_flag_and_one_counter_step(self):
        player = self.create()
        self.assertEqual(self.step(player, 4, 2)[0], "skip")
        self.assertEqual(self.step(player, 8, 2), ("click", {"x":43, "y":52}))
        self.assertEqual(self.step(player, 12, 1, {1})[0], "skip")
        ack = {"ok":True, "tool":"click", "run_frame":9}
        self.assertEqual(self.step(player, 16, 2, ack=ack)[0], "skip")
        self.assertEqual(self.step(player, 20, 1)[0], "skip")
        self.assertEqual(self.step(player, 24, 1)[0], "skip")
        self.assertEqual(self.step(player, 28, 1, {1})[0], "skip")
        self.assertEqual(self.step(player, 32, 1, {1})[0], "click")
        self.assertEqual(player.confirmed_flags, {1})
        ack["run_frame"] = 33
        self.assertEqual(self.step(player, 36, 0, {1, 2}, ack)[0], "skip")
        self.assertEqual(self.step(player, 40, 0, {1, 2}), ("click", {"x":31, "y":31}))

    def test_without_a_budget_or_with_an_unrequested_flag_the_player_waits(self):
        for balance, flags in [(None, ()), (0, ()), (2, {1,2})]:
            player = self.create()
            for frame in (4, 8, 12, 16):
                self.assertEqual(self.step(player, frame, balance, flags)[0], "skip")

    def test_rejected_help_and_extra_flags_do_not_release_square_clicks(self):
        for ok, flags in [(False, (1,)), (True, (1,2))]:
            player = self.create()
            self.step(player, 4, 3)
            self.assertEqual(self.step(player, 8, 3)[0], "click")
            ack = {"tool":"click", "run_frame":9, "ok":ok}
            for frame in (12,16,20):
                self.assertEqual(self.step(player, frame, 2, flags, ack)[0], "skip")
            self.assertFalse(player.confirmed_flags)
