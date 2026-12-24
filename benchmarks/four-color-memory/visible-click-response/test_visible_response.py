"""Exercise full camera callbacks and actual receipt ordering at a response boundary."""
import unittest

from flash_sequence import WAIT
import test_added_light as existing


class VisibleResponseTests(unittest.TestCase):
    def round_two(self, next_pad=1):
        game = existing.AddedLightTests()
        game.setUp()
        first = game.first()
        self.assertEqual(game.reply([existing.board((0,)), existing.board()], game.receipt("click")), WAIT)
        self.assertEqual(game.reply([existing.board((next_pad,)), existing.board()]), first)
        return game

    def test_distinct_target_can_be_sent_while_predecessor_is_lit(self):
        game = self.round_two()
        action = game.reply([existing.board((0,))], game.receipt("click"))
        self.assertEqual(action[0], "click")
        self.assertEqual(game.reply([existing.board((0,)), existing.board(), existing.board((1,))],
                                    game.receipt("click")), WAIT)
        self.assertEqual(game.player.phase, "echo")
        self.assertEqual(game.reply([existing.board((1,)), existing.board()]), WAIT)
        self.assertEqual(game.player.phase, "cue")

    def test_repeat_requires_darkness_before_the_next_request(self):
        game = self.round_two(0)
        self.assertEqual(game.reply([existing.board((0,))] * 3, game.receipt("click")), WAIT)
        self.assertEqual(game.reply([existing.board()])[0], "click")
        self.assertEqual(game.reply([existing.board()] * 3, game.receipt("click")), WAIT)
        self.assertFalse(game.player.saw_echo)

    def test_wrong_overlapping_or_returning_light_stops(self):
        for events in [[(2,)], [(0, 1)], [(), (0,)]]:
            with self.subTest(events=events):
                game = self.round_two()
                self.assertEqual(game.reply([existing.board((0,))], game.receipt("click"))[0], "click")
                self.assertEqual(game.reply([existing.board(t) for t in events], game.receipt("click")), WAIT)
                self.assertEqual(game.player.phase, "stopped")

    def test_unapplied_replaced_or_missing_input_cannot_confirm(self):
        for invalid in ("pre-application", "replaced", "missing frame"):
            with self.subTest(invalid=invalid):
                game = self.round_two()
                self.assertEqual(game.reply([existing.board((0,))], game.receipt("click"))[0], "click")
                receipt = game.receipt("click")
                if invalid == "pre-application":
                    receipt["run_frame"] += 1
                elif invalid == "replaced":
                    receipt["replaced"] = True
                else:
                    game.tick += 1
                self.assertEqual(game.reply([existing.board((1,)), existing.board()], receipt), WAIT)
                self.assertEqual(game.player.phase, "stopped")
