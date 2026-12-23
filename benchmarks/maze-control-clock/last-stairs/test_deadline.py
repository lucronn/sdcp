"""Check the final-step rule in the rebuilt contestant, including the ordinary fallbacks."""
from pathlib import Path
import sys
import unittest


class DeadlineTests(unittest.TestCase):
    def setUp(self):
        self.board = ["#"] * 600
        self.player, self.stairs = 94, 97
        self.board[93:98] = list("f@..>")
        self.hud = {"floor": 5, "nutrients": 8, "score": 40, "battery": 10}

    def choice(self, remaining, key="ArrowUp", **info):
        from agent import deadline_stair_step
        clock = dict(fps=20, grid_frames=4, remaining_s=remaining)
        clock.update(info)
        return deadline_stair_step(clock, self.board, self.player, self.stairs, self.hud, key)

    def test_three_step_exit_and_last_possible_confirmation(self):
        self.assertEqual(self.choice(1.4), "ArrowRight")
        self.assertEqual(self.choice(1.2), "ArrowUp")

    def test_immediate_harvest_needs_time_for_both(self):
        self.assertEqual(self.choice(1.8, "ArrowLeft"), "ArrowLeft")
        self.assertEqual(self.choice(1.4, "ArrowLeft"), "ArrowRight")

    def test_other_shortest_step_survives_a_tie(self):
        self.stairs = 65
        self.board[97] = "."
        self.board[64:66] = ".>"
        self.assertEqual(self.choice(2.4, "ArrowRight"), "ArrowRight")

    def test_invalid_clock_uses_original_move(self):
        for clock in (None, True, "1", 0, float("nan"), float("inf"), 5.2):
            with self.subTest(clock=clock):
                self.assertEqual(self.choice(clock), "ArrowUp")
        self.assertEqual(self.choice(2, grid_frames=8), "ArrowUp")

    def test_blocked_route_or_incomplete_board(self):
        self.board[95] = "f"
        self.assertEqual(self.choice(3), "ArrowUp")
        self.board[95] = "?"
        self.assertEqual(self.choice(3), "ArrowUp")

    def test_partial_hud_insufficient_charge_and_value(self):
        for field, value in (("score", 41), ("battery", 3), ("nutrients", None)):
            original = self.hud[field]
            self.hud[field] = value
            self.assertEqual(self.choice(3), "ArrowUp")
            self.hud[field] = original
        self.hud.update(nutrients=4, score=20)
        self.assertEqual(self.choice(3), "ArrowUp")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(sys.argv.pop(1)).resolve()))
    unittest.main()
