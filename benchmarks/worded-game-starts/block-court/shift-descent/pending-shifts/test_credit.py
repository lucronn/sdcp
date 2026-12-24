"""Exercise the specific compound-command receipts from the frame-124 correction."""

import unittest
from types import SimpleNamespace
from falling_blocks import HorizontalRun, Rotation

SHAPE = ((0, 0), (1, 0), (2, 0), (3, 0))
PILE = frozenset({(8, 18), (9, 18), (8, 19), (9, 19)})


class MovementCredit(unittest.TestCase):
    def setUp(self):
        self.prior = HorizontalRun(
            Rotation(120, SHAPE, 2, 5, PILE), 1, 3, "ArrowRight", 4, "ArrowDown"
        )
        self.sample = Rotation(124, SHAPE, 3, 6, PILE)
        self.obs = SimpleNamespace(
            frame=124,
            info={"grid_frames": 4},
            held={"keys": ["ArrowDown"], "buttons": []},
            last_action={
                "frame": 124,
                "tool": "sequence",
                "ok": True,
                "run_frame": 121,
                "received_frame": 121,
            },
        )

    def next_run(self, target=4):
        return HorizontalRun.next_press(
            self.prior, self.obs, self.sample, target, "ArrowRight"
        )

    def test_credit_waits_for_one_unseen_shift(self):
        for keys in ([], ["ArrowRight"], ["ArrowDown"]):
            self.obs.held["keys"] = keys
            self.assertIsNone(self.next_run())

    def test_wrong_receipt_different_target_or_other_input_discards_credit(self):
        self.assertEqual(self.next_run(5).issued, 1)
        self.obs.held["buttons"] = ["left"]
        self.assertEqual(self.next_run().issued, 1)
        self.obs.held["buttons"] = []
        self.obs.last_action["tool"] = "press_key"
        self.assertEqual(self.next_run().issued, 1)

    def test_new_piece_or_missed_cadence_does_not_inherit_credit(self):
        self.sample = Rotation(124, SHAPE, 3, 1, PILE)
        self.assertEqual(self.next_run().issued, 1)
        self.sample = Rotation(124, SHAPE, 3, 6, frozenset())
        self.assertEqual(self.next_run().issued, 1)
        self.sample = Rotation(124, SHAPE, 3, 6, PILE)
        self.obs.frame = 128
        self.assertEqual(self.next_run().issued, 1)


if __name__ == "__main__":
    unittest.main()
