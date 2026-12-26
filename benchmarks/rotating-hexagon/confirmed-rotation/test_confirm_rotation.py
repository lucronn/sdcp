import unittest
from types import SimpleNamespace
from unittest.mock import patch

from hexagon import ColorHexagon


class ConfirmRotation(unittest.TestCase):
    def setUp(self):
        self.player = ColorHexagon()
        self.stacks = [[5], [0], [], [], [2], [7]]
        self.before = self.stacks, [(49, 4, 5)]
        rotated = self.stacks[1:] + self.stacks[:1]
        self.landed = rotated, [(40, 4, 5)]
        self.earlier = rotated, [(41, 4, 5)]

    def turn(
        self,
        frame,
        board,
        *,
        prior=None,
        receipt=None,
        missing=False,
        viewport=(800, 700),
        last_time=None,
        before_time=None,
        expected_image=b"now",
    ):
        self.assertTrue(frame % 4 == 0)
        ack = dict(
            ok=True,
            tool="press_key" if frame == 104 else "skip",
            frame=frame,
            run_frame=frame - 2,
            received_frame=frame - 1,
        )
        ack.update(receipt or {})
        now = frame / 20
        packet = SimpleNamespace(
            frame=frame,
            image=b"now",
            last_action=ack,
            info=dict(width=viewport[0], height=viewport[1], fps=20, grid_frames=4),
            frames=[]
            if missing
            else [
                (now - 0.05 if before_time is None else before_time, b"earlier"),
                (now if last_time is None else last_time, expected_image),
            ],
        )

        def read(image, components):
            return prior if image == b"earlier" else board

        with patch("hexagon.read_board", side_effect=read):
            return self.player.decide(b"now", now, None, obs=packet, decode=lambda jpg, width: jpg)

    def start(self):
        self.assertEqual(self.turn(100, self.before), ("press_key", {"key": "ArrowLeft"}))

    def wait(self, **kw):
        self.assertEqual(self.turn(104, self.before, **kw), ("skip", {}))

    def test_two_pictures_confirm_the_requested_rotation(self):
        self.start()
        self.wait()
        self.assertEqual(
            self.turn(108, self.landed, prior=self.earlier), ("press_key", {"key": "ArrowLeft"})
        )

    def test_require_both_receipts_and_intervening_turn(self):
        for change in (
            {"dropped": True},
            {"notice": "replaced"},
            {"run_frame": 100},
            {"ok": False},
            {"frame": 108},
            {"tool": "skip"},
        ):
            with self.subTest(change=change):
                self.player = ColorHexagon()
                self.start()
                self.wait(receipt=change)
                self.assertEqual(self.turn(108, self.landed, prior=self.earlier), ("skip", {}))
        self.player = ColorHexagon()
        self.start()
        self.assertEqual(self.turn(108, self.landed, prior=self.earlier), ("skip", {}))

    def test_reject_changed_piece_stack_or_clock(self):
        for kw in (
            dict(prior=self.before),
            dict(prior=(self.landed[0], [(39, 4, 5)])),
            dict(prior=(self.landed[0], [(41, 4, 7)])),
            dict(prior=self.earlier, missing=True),
            dict(prior=self.earlier, receipt={"tool": "press_key"}),
            dict(prior=self.earlier, before_time=5.3),
            dict(prior=self.earlier, last_time=5.35),
            dict(prior=self.earlier, expected_image=b"other"),
            dict(prior=self.earlier, viewport=(1000, 700)),
        ):
            self.player = ColorHexagon()
            self.start()
            self.wait()
            self.assertEqual(self.turn(108, self.landed, **kw), ("skip", {}))
        for board in (
            self.before,
            (self.landed[0], [(40, 4, 7)]),
            (self.landed[0], [(40, 4, 5), (50, 3, 2)]),
            (self.landed[0], [(50, 4, 5)]),
        ):
            self.player = ColorHexagon()
            self.start()
            self.wait()
            self.assertEqual(self.turn(108, board, prior=self.earlier), ("skip", {}))

    def test_normal_cooldown_survives_failed_confirmation(self):
        self.start()
        self.wait(receipt={"error": "late"})
        self.assertEqual(self.turn(108, self.landed, prior=self.earlier), ("skip", {}))
        self.assertEqual(self.turn(112, self.landed), ("press_key", {"key": "ArrowLeft"}))
