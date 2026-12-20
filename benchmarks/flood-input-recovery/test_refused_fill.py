"""Exercise delivery reconciliation against the actual competition flood reader."""

from pathlib import Path
from types import SimpleNamespace
import unittest

from PIL import Image
from agent import component_boxes, game_thumbnail
from flood_puzzle import FloodPuzzle


class RefusedFill(unittest.TestCase):
    def setUp(self):
        jpeg = (
            Path(__file__).parent / "fixtures/flood-double-outline.jpg"
        ).read_bytes()
        self.image = game_thumbnail(jpeg, 640)
        self.reader = FloodPuzzle()
        self.first = self.step(20, {})
        self.assertEqual(self.first[0], "click")

    def step(self, frame, receipt, image=None):
        obs = SimpleNamespace(
            info=dict(width=768, height=700),
            elapsed_s=frame / 20,
            frame=frame,
            last_action=receipt,
        )
        return self.reader.decide(
            self.image if image is None else image, obs, component_boxes
        )

    def test_dated_refusal_retries_the_same_move_and_keeps_remaining_plan(self):
        rest = list(self.reader.moves)
        self.assertEqual(
            self.step(24, dict(tool="click", ok=False, frame=24)), self.first
        )
        self.assertEqual(list(self.reader.moves), rest)
        self.assertEqual(
            self.step(28, dict(tool="click", ok=True, frame=28)), ("skip", {})
        )

    def test_explicit_substitution_survives_unreadable_picture(self):
        blank = Image.new("RGB", self.image.size, "#aaaaaa")
        self.assertEqual(
            self.step(
                24,
                dict(tool="skip", ok=True, notice="reply discarded", frame=24),
                blank,
            ),
            ("skip", {}),
        )
        self.assertEqual(
            self.step(28, dict(tool="skip", ok=True, frame=28)), self.first
        )

    def test_ordinary_skip_and_old_refusal_do_not_retry(self):
        self.assertEqual(
            self.step(24, dict(tool="click", ok=False, frame=20)), ("skip", {})
        )
        self.assertEqual(
            self.step(28, dict(tool="skip", ok=True, frame=28)), ("skip", {})
        )
        self.assertEqual(
            self.step(32, dict(tool="click", ok=False, frame=32)), ("skip", {})
        )

    def test_same_frame_and_acknowledged_unchanged_picture_do_not_repeat(self):
        self.assertEqual(
            self.step(20, dict(tool="click", ok=False, frame=20)), ("skip", {})
        )
        self.assertEqual(
            self.step(24, dict(tool="click", ok=True, frame=24)), ("skip", {})
        )
        self.assertEqual(
            self.step(28, dict(tool="skip", ok=True, frame=28)), ("skip", {})
        )


if __name__ == "__main__":
    unittest.main()
