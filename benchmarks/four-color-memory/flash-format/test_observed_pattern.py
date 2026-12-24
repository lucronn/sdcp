import unittest
from types import SimpleNamespace

from agent import UnfamiliarGame, component_boxes
from flash_sequence import GrowingPattern, WAIT
from test_added_light import board


class ObservedPatternTests(unittest.TestCase):
    def test_neutral_route_requires_affirmative_task_and_direct_start(self):
        goal = "repeat the growing pattern of flashing pads in order."
        controls = "press any key to start. click the colored pads in order."
        for instruction, objective, eligible in (
            (controls, goal, True), (controls, "do not " + goal, False),
            ("click the colored pads.", goal, False),
            (controls, "choose any flashing pad.", False),
        ):
            game = UnfamiliarGame()
            game.configure(instruction, objective)
            self.assertEqual(isinstance(game.flash, GrowingPattern), eligible)

    def setUp(self):
        self.reader = GrowingPattern("Enter", component_boxes)
        self.tick = 0

    def see(self, images, ack=None):
        first = self.tick + 1
        self.tick += len(images)
        return self.reader.decide(SimpleNamespace(
            frame=self.tick, elapsed_s=self.tick / 20,
            last_action=dict(tool=ack, ok=True, run_frame=first) if ack else {},
            frames=[(t / 20, img) for t, img in enumerate(images, first)],
            info=dict(fps=20, width=240, height=240)))

    def flash(self, pad, ack=None):
        return self.see([board((pad,)), board()], ack)

    def first_round(self):
        self.assertEqual(self.see([board(), board()])[0], "press_key")
        click = self.flash(0, "press_key")
        self.assertEqual(click[0], "click")
        self.assertEqual(self.flash(0, "click"), WAIT)
        return click

    def test_single_changed_opener_infers_added_and_echoes_cannot_extend_pattern(self):
        first = self.first_round()
        self.assertEqual(self.flash(1), first)
        second = self.flash(0, "click")
        self.assertNotEqual(second, first)
        self.assertEqual(self.flash(1, "click"), WAIT)
        self.assertEqual(self.reader.sequence, [0, 1])
        self.assertEqual(self.reader.presentation, "added")

    def test_ambiguous_opener_stays_unanswered_and_can_be_resolved_later(self):
        first = self.first_round()
        self.assertEqual(self.flash(0), WAIT)
        self.assertEqual(self.see([board()] * 600), WAIT)
        self.assertIsNone(self.reader.presentation)
        self.assertEqual(self.flash(0), first)
        self.assertEqual(self.reader.sequence, [0, 0])
        self.assertEqual(self.reader.presentation, "replay")

    def test_confirmed_replay_requires_complete_prefix(self):
        first = self.first_round()
        self.assertEqual(self.flash(0), WAIT)
        self.assertEqual(self.flash(1), first)
        self.assertEqual(self.flash(0, "click")[0], "click")
        self.assertEqual(self.flash(1, "click"), WAIT)
        self.assertEqual(self.flash(0), WAIT)
        self.assertEqual(self.flash(2), WAIT)
        self.assertEqual(self.reader.phase, "stopped")

    def test_conflict_or_missing_receipt_stops(self):
        self.first_round()
        self.assertEqual(self.flash(1)[0], "click")
        self.assertEqual(self.flash(0), WAIT)
        self.assertEqual(self.reader.phase, "stopped")

    def test_missing_picture_while_waiting_stops(self):
        self.first_round()
        self.assertEqual(self.flash(0), WAIT)
        self.tick += 1
        self.assertEqual(self.flash(1), WAIT)
        self.assertEqual(self.reader.phase, "stopped")
