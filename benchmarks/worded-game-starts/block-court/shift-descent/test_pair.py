"""Boundary checks for the paired action, in addition to the original source suite."""

import unittest
from types import SimpleNamespace

from falling_blocks import shift_and_descend


class PairTests(unittest.TestCase):
    def setUp(self):
        self.obs = SimpleNamespace(
            info={"grid_frames": 4},
            frame=12,
            held={"buttons": [], "keys": []},
            last_action={"ok": True, "frame": 12},
        )
        self.piece = {(4, 2), (5, 2), (4, 3), (5, 3)}

    def move(self, pile=frozenset(), target=1, height=20):
        return shift_and_descend(
            self.obs,
            self.piece,
            pile,
            target,
            height,
            "ArrowLeft" if target < 4 else "ArrowRight",
            "ArrowDown",
        )

    def test_clear_in_both_directions(self):
        for column, key in ((1, "ArrowLeft"), (6, "ArrowRight")):
            tool, params = self.move(target=column)
            self.assertEqual(tool, "sequence")
            self.assertEqual(
                [x["keys"] for x in params["steps"]], [[key], ["ArrowDown"], []]
            )
        self.obs.held["keys"] = ["ArrowLeft"]
        self.assertEqual(self.move()[1]["steps"][0], {"keys": [], "duration_frames": 1})

    def test_each_swept_cell_and_floor(self):
        for x in range(1, 6):
            for y in range(2, 6):
                self.assertIsNone(self.move({(x, y)}))
        self.assertIsNone(self.move(height=5))
        self.assertIsNotNone(self.move({(0, 5), (3, 6)}))

    def test_final_shift_and_conflicting_input_use_original_action(self):
        for target in (3, 4, 5):
            self.assertIsNone(self.move(target=target))
        for held in (
            {"keys": ["ArrowUp"], "buttons": []},
            {"keys": [], "buttons": ["left"]},
            {},
        ):
            self.obs.held = held
            self.assertIsNone(self.move())

    def test_failed_or_stale_receipt_and_other_cadence(self):
        for extra in (
            {"notice": "replaced"},
            {"error": "failed"},
            {"ok": False},
            {"frame": 8},
        ):
            self.obs.last_action = {"ok": True, "frame": 12, **extra}
            self.assertIsNone(self.move())
        self.obs.last_action = {"ok": True, "frame": 12}
        self.obs.info["grid_frames"] = 2
        self.assertIsNone(self.move())


if __name__ == "__main__":
    unittest.main()
