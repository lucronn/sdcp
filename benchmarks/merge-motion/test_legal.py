"""Exercise the revised vote using the packaged slide rules."""
import unittest
from unittest.mock import patch

import agent


class LegalChoice(unittest.TestCase):
    single = (1,) + (0,) * 15

    def choose(self, preferences, board=single):
        with patch.object(agent, "merge_direction", side_effect=preferences) as planner:
            result = agent.majority_merge_turn(board, 0)
            self.assertEqual(planner.call_count, len(preferences))
            return result

    def test_blocked_winner_and_supported_runner_up(self):
        choice, spawns = self.choose([0] * 29 + [1])
        self.assertEqual(choice, 1)
        self.assertEqual(len(spawns), 30)
        self.assertTrue(any(agent.slide_move(b, 0)[0] == b for b in spawns))
        self.assertTrue(all(agent.slide_move(b, choice)[0] != b for b in spawns))

    def test_tie_or_unsupported(self):
        self.assertIsNone(self.choose([1, 1, 2, 2] * 7 + [0, 0]))
        self.assertIsNone(self.choose([0] * 30))

    def test_ranks_have_different_weights(self):
        choice, _ = self.choose([1, 2] * 15)
        self.assertEqual(choice, 1)

    def test_crowded_board_checks_rare_tiles_too(self):
        board = (2, 3, 1, 0, 4, 3, 2, 0, 1, 1, 2, 1, 6, 5, 3, 2)
        choice, spawns = self.choose([2, 1, 3, 1, 2, 3], board)
        self.assertEqual(choice, 2)
        self.assertEqual(len(spawns), 6)
        self.assertTrue(all(agent.slide_move(b, choice)[0] != b for b in spawns))
        self.assertIsNone(self.choose([2] * 5 + [None], board))


if __name__ == "__main__":
    unittest.main()
