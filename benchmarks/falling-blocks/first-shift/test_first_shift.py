"""A new picture may show gravity but not the first accepted sideways press."""
from dataclasses import replace
from types import SimpleNamespace
import unittest

from falling_blocks import HorizontalRun, Rotation


class FirstShiftTest(unittest.TestCase):
    def setUp(self):
        self.sample = Rotation(852, ((0, 0), (1, 0), (1, 1), (2, 1)), 3, 1, frozenset({(0, 19)}))
        self.obs = SimpleNamespace(
            frame=852, info={"fps": 20, "grid_frames": 4},
            last_action={"frame": 852, "tool": "press_key", "ok": True,
                         "run_frame": 849, "received_frame": 849},
        )

    def previous(self, col=3, target=2):
        key = "ArrowLeft" if col > target else "ArrowRight"
        self.obs.held = {"keys": [key], "buttons": []}
        self.obs.program = [dict(self.obs.held), {"keys": [], "buttons": []}]
        return HorizontalRun(replace(self.sample, frame=848, column=col, row=0), col, 1, key, target)

    def advance(self, prior, width=10, **changes):
        sample = replace(self.sample, **changes)
        return HorizontalRun.next_press(prior, self.obs, sample, prior.target, prior.key, plain_width=width)

    def test_pending_after_one_or_two_rows_in_both_directions(self):
        for column, target in ((3, 2), (4, 5)):
            for distance in (1, 2):
                prior = self.previous(column, target)
                self.assertIsNone(self.advance(prior, column=column, row=distance))
                again = HorizontalRun.next_press(None, self.obs, self.sample, target, prior.key, plain_width=10)
                self.assertEqual(again.issued, 1)

    def test_wall_uses_shape_and_board_width(self):
        for column, target, width in ((1, 0, 10), (6, 7, 10), (8, 9, 12)):
            prior = self.previous(column, target)
            self.assertIsNotNone(self.advance(prior, width, column=column))

    def test_existing_stationary_compound_and_nested_behavior(self):
        prior = self.previous()
        self.assertEqual(self.advance(prior, row=0).issued, 2)
        self.assertEqual(self.advance(prior, None).issued, 2)
        self.obs.last_action["tool"] = "sequence"
        self.assertEqual(self.advance(replace(prior, paired_down="ArrowDown")).issued, 2)

    def test_inconsistent_evidence(self):
        prior = self.previous()
        for changes in (dict(row=3), dict(shape=((0, 0),)), dict(pile=frozenset()), dict(column=4)):
            self.assertIsNotNone(self.advance(prior, **changes))
        self.assertIsNotNone(self.advance(self.previous(target=1)))
        for key, value in (("frame", 851), ("received_frame", 853), ("run_frame", 848),
                           ("ok", False), ("dropped", True), ("refused", True), ("replaced", True)):
            with self.subTest(key=key):
                original = self.obs.last_action
                self.obs.last_action = {**original, key: value}
                self.assertIsNotNone(self.advance(prior))
                self.obs.last_action = original

    def test_conflicting_inputs_or_clock(self):
        prior = self.previous()
        self.obs.info["fps"] = 25
        self.assertIsNotNone(self.advance(prior))
        self.obs.info["fps"] = 20
        for program in ([], [{"keys": ["ArrowRight"], "buttons": []}],
                        [{"keys": [], "buttons": ["left"]}]):
            self.obs.program = program
            self.assertIsNotNone(self.advance(prior))
        prior = self.previous()
        self.obs.held["keys"] = []
        self.assertIsNotNone(self.advance(prior))


if __name__ == "__main__":
    unittest.main()
