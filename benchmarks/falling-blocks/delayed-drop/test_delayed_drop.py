"""A repeated camera packet may hide the first accepted soft drop."""
from io import BytesIO
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from PIL import Image

from falling_blocks import BlockPlayer, SKIP
from growing_trail import Grid

DOWN = "ArrowDown"
SINGLE = ("press_key", {"key": DOWN})


class DelayedDrop(TestCase):
    def setUp(self):
        self.plan = self.enterContext(patch("falling_blocks.placement", return_value=(0, 2)))
        self.reset_player()

    def reset_player(self):
        self.player = BlockPlayer(("ArrowLeft", "ArrowRight", "ArrowUp", DOWN))
        self.player.pile = {(9, 19)}
        self.player.grid = Grid(
            np.arange(7, 107, 10), np.arange(7, 207, 10), (0, 0, 103, 203),
            np.zeros(3), np.zeros(3), (204, 104),
        )

    def picture(self, frame, row, *, column=2, held=False):
        cells = self.player.pile | {(x, y) for x in (column, column + 1) for y in (row, row + 1)}
        image = Image.new("RGB", (104, 204))
        for x, y in cells:
            image.putpixel((7 + 10 * x, 7 + 10 * y), (240, 130, 25))
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        data = buffer.getvalue()
        keys = [DOWN] if held else []
        program = [{"keys": [], "buttons": []}]
        if held:
            program.insert(0, {"keys": keys, "buttons": []})
        return SimpleNamespace(
            frame=frame, elapsed_s=frame / 20, image=data,
            info={"grid_frames": 4, "fps": 20, "controls": "Down speeds its fall."},
            held={"keys": keys, "buttons": []}, program=program,
            frames=[(tick / 20, data) for tick in range(frame - 3, frame + 1)],
            last_action={"tool": "press_key" if held else "skip", "ok": True, "frame": frame,
                         "run_frame": frame - 3, "received_frame": frame - 3},
        )

    def start(self, row=5):
        self.assertEqual(self.player.decide(self.picture(8, row)), SINGLE)
        return self.picture(12, row, held=True)

    def wait(self, row=5):
        self.assertEqual(self.player.decide(self.start(row)), SKIP)
        return self.picture(16, row + 1)

    def test_one_row_after_one_wait(self):
        action, params = self.player.decide(self.wait())
        self.assertEqual(action, "sequence")
        steps = [(step["keys"], step["duration_frames"]) for step in params["steps"]]
        self.assertEqual(steps, [([], 1), ([DOWN], 1), ([], 1), ([DOWN], 1), ([], 0)])
        self.assertEqual(self.plan.call_count, 2)

    def test_first_press_must_start_idle(self):
        press = self.picture(8, 5)
        press.program[0]["keys"] = ["ArrowLeft"]
        self.assertEqual(self.player.decide(press), SINGLE)
        self.assertEqual(self.player.decide(self.picture(12, 5, held=True)), SKIP)
        self.assertEqual(self.player.decide(self.picture(16, 6)), SINGLE)

    def test_receipts_and_all_four_images_are_required(self):
        for phase in ("press", "wait"):
            for fault in ("dropped", "replaced", "notice", "refused", "clock", "image", "keys", "program"):
                with self.subTest(phase=phase, fault=fault):
                    self.reset_player()
                    repeat = self.start()
                    lower = self.picture(16, 6)
                    packet = repeat if phase == "press" else lower
                    if fault == "clock":
                        packet.frames.pop()
                    elif fault == "image":
                        packet.frames[0] = (packet.frames[0][0], b"another picture")
                    elif fault == "program":
                        packet.program[-1]["keys"] = ["ArrowRight"]
                    elif fault == "keys":
                        packet.held["buttons"] = [1]
                    else:
                        packet.last_action[fault] = True
                    self.assertEqual(self.player.decide(repeat), SKIP)
                    self.assertEqual(self.player.decide(lower), SINGLE)

    def test_two_repeats_expire_the_press(self):
        self.wait()
        self.assertEqual(self.player.decide(self.picture(16, 5)), SKIP)
        self.assertEqual(self.player.decide(self.picture(20, 6)), SINGLE)

    def test_gravity_or_sideways_motion(self):
        self.wait()
        self.assertEqual(self.player.decide(self.picture(16, 7)), SINGLE)
        self.reset_player()
        self.wait()
        self.plan.return_value = (0, 3)
        self.assertEqual(self.player.decide(self.picture(16, 6, column=3)), SINGLE)

    def test_new_plan_wins(self):
        lower = self.wait()
        self.plan.return_value = (0, 1)
        self.assertEqual(self.player.decide(lower), ("press_key", {"key": "ArrowLeft"}))

    def test_guard_six_rows(self):
        self.player.pile.add((3, 13))
        self.assertEqual(self.player.decide(self.wait()), SINGLE)

    def test_changed_pile(self):
        self.wait()
        self.player.pile.add((8, 19))
        self.assertEqual(self.player.decide(self.picture(16, 6)), SINGLE)

    def test_missing_observation(self):
        missing = self.wait()
        missing.image = None
        self.assertEqual(self.player.decide(missing), SKIP)
        self.assertEqual(self.player.decide(self.picture(20, 6)), SINGLE)

    def test_other_layout_uses_its_normal_path(self):
        self.player.on_nested_grid = True
        self.assertEqual(self.player.decide(self.wait()), SINGLE)
