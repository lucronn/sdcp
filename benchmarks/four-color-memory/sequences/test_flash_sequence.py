from types import SimpleNamespace
import unittest

from agent import flash_start, UnfamiliarGame
from flash_sequence import FlashSequence, find_pads
from PIL import Image


class SequenceTests(unittest.TestCase):
    def test_requires_flash_sequence_and_named_start(self):
        rules = "Click the yellow pad to begin. Click the colored pads in the order they flashed."
        self.assertEqual(flash_start(rules, "Watch the pads flash. Repeat each sequence in order as it grows."), "yellow")
        self.assertIsNone(flash_start(rules, "Match pairs of cards."))
        self.assertIsNone(flash_start("Click the center to begin.", "Repeat a flashing sequence."))

    def test_dispatches_normal_unfamiliar_game(self):
        game = UnfamiliarGame()
        game.configure("click the blue pad to start. click pads in order.", "repeat each sequence of flashing pads.")
        self.assertIsInstance(game.flash, FlashSequence)

    def test_uniform_picture_cannot_supply_pads(self):
        self.assertFalse(find_pads(Image.new("HSV", (80, 80), (1, 254, 200))))

    def test_same_pad_twice_needs_darkness(self):
        game = FlashSequence("yellow")
        game.previous_round, game.phase = ("blue",), "listen"
        for i, lights in enumerate((("blue",), ("blue",), (), ("blue",), ())):
            game.observe(i * .05, lights)
        self.assertEqual(game.observed, ["blue", "blue"])

    def test_rejects_missing_or_ambiguous_prefix(self):
        for lights in (("red",), ("blue", "yellow")):
            with self.subTest(lights=lights):
                game = FlashSequence("yellow")
                game.previous_round, game.phase = ("blue",), "listen"
                game.observe(.5, lights)
                self.assertEqual(game.phase, "stopped")

    def test_input_echo_is_excluded_from_next_round(self):
        game = FlashSequence("red")
        game.phase, game.sent_color = "echo", "green"
        for t, lights in ((1, ()), (1.1, ("green",)), (1.3, ()), (1.7, ("red",))):
            game.observe(t, lights)
        self.assertEqual(game.observed, ["red"])

    def test_refused_and_missing_receipts_stop(self):
        for ack in ({}, {"tool":"click","ok":False}, {"tool":"click","ok":True,"dropped":[1]}):
            game = FlashSequence("green")
            game.await_receipt = True
            game.receipt(ack)
            self.assertEqual(game.phase, "stopped")

    def test_missing_camera_frame_stops_playback(self):
        game = FlashSequence("blue")
        game.phase, game.previous_frame = "listen", 20
        obs = SimpleNamespace(last_action={}, history=[], frames=[(1.2, b"")], info={"fps":20})
        self.assertEqual(game.decide(obs), ("skip", {}))
        self.assertEqual(game.phase, "stopped")
