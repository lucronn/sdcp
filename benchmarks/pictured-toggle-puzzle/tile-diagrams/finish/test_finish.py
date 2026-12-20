import unittest
from types import SimpleNamespace

from test_pictured_tile_effects import board
from tile_toggle import TogglePuzzle


class FinishWait(unittest.TestCase):
    def setUp(self):
        self.player = TogglePuzzle(True)
        self.goal = (1 << 25) - 1
        self.before = self.goal ^ 1
        self.frame = 0
        self.see(self.before, 0)
        self.player.effects[0] = 1
        self.assertEqual(self.see(self.before, .2)[0], "click")
        self.assertEqual(self.player.forecast["source"], "measured")
        self.assertEqual(self.player.forecast["expected"], self.goal)

    def see(self, state, seconds, action="skip", accepted=True):
        self.frame += 4
        obs = SimpleNamespace(info={"width": 248, "height": 248}, frame=self.frame,
                              elapsed_s=seconds, last_action={"tool": action, "ok": accepted, "frame": self.frame})
        return self.player.decide(board(state), obs)

    def test_flash_after_confirming_the_goal_does_not_trigger_a_click(self):
        self.see(self.goal, .4, "click")
        self.assertEqual(self.see(self.goal, .6)[0], "skip")
        self.assertIsNone(self.player.pending)
        for i in range(2):
            self.assertEqual(self.see(self.before, .8 + .2 * i)[0], "skip")
        self.assertEqual(self.see(self.before, 2.9)[0], "click")

    def test_a_rejected_winning_click_can_be_retried_immediately_when_settled(self):
        self.assertEqual(self.see(self.before, .4, "click", False)[0], "skip")
        self.assertEqual(self.see(self.before, .6)[0], "skip")
        self.assertEqual(self.see(self.before, .8)[0], "click")
        self.assertEqual(self.player.finish_until, 0)
