"""A pictured press can move the measured center without moving the flag control."""
import unittest

import minefield as field


class PressedFlagTests(unittest.TestCase):
    def setUp(self):
        self.player = field.Minefield()
        self.player.mark_anchor = (20,60)
        self.player.button = (True,20,61)
        self.player.mark_ink = frozenset((y,x) for y in range(8) for x in range(16))
        self.player.button_ink = self.player.mark_ink - {(0,0),(0,1)}
        self.player.mode_sent = True

    def test_witnessed_press_establishes_one_stable_pressed_position(self):
        self.assertTrue(self.player.same_mark_control())
        self.assertEqual(self.player.pressed_anchor, (20,61))
        self.player.mode_sent = False
        self.assertTrue(self.player.same_mark_control())
        self.player.button = (True,20,62)
        self.assertFalse(self.player.same_mark_control())

    def test_unacknowledged_or_unpressed_control_cannot_move(self):
        self.player.sent_frame = 80
        self.assertFalse(self.player.same_mark_control())
        self.player.sent_frame = None
        self.player.button = (False,20,61)
        self.assertFalse(self.player.same_mark_control())
        self.player.button = (True,20,61)
        self.player.mode_sent = False
        self.assertFalse(self.player.same_mark_control())

    def test_moved_replaced_and_missing_pixels_are_rejected(self):
        self.player.button = (True,22,60)
        self.assertFalse(self.player.same_mark_control())
        self.player.button = (True,20,61)
        self.player.button_ink = frozenset((y+2,x) for y,x in self.player.mark_ink)
        self.assertFalse(self.player.same_mark_control())
        self.player.button_ink = None
        self.assertFalse(self.player.same_mark_control())
