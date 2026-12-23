import unittest

from agent import Agent


class HeldFlightTests(unittest.TestCase):
    def setUp(self):
        self.player = Agent()
        self.receipt = dict(tool="sequence", ok=True, frame=104, run_frame=101, received_frame=101)

    def reverse(self):
        self.player.turn_cooldown = 2
        self.assertEqual(self.player.held_flight_keys(("s",), 100, 4, None), ("s",))
        self.player.turn_cooldown = 1

    def test_hold_for_one_matching_receipt(self):
        self.reverse()
        self.assertEqual(self.player.held_flight_keys(("d", "w"), 104, 4, self.receipt), ("s",))
        self.assertEqual(self.player.held_flight_keys(("d", "w"), 104, 4, self.receipt), ("d", "w"))

    def test_discard_on_refusal_replacement_or_wrong_clock(self):
        for fields in (
            {"ok": False},
            {"run_frame": 100},
            {"received_frame": 105},
            {"frame": 102},
            {"tool": "skip"},
            {"dropped": [{"code": "reload"}]},
            {"notice": "late"},
            {"replaced": True},
        ):
            with self.subTest(fields=fields):
                self.reverse()
                self.assertEqual(
                    self.player.held_flight_keys(("w",), 104, 4, {**self.receipt, **fields}), ("w",)
                )
                self.assertIsNone(self.player.pending_flight_turn)

    def test_missing_position_gap_and_reset(self):
        for frame, grid, missing in ((108, 4, 0), (104, None, 0), (104, 4, 1)):
            self.reverse()
            self.player.missing = missing
            self.assertEqual(self.player.held_flight_keys(("a",), frame, grid, self.receipt), ("a",))
            self.player.missing = 0
        self.reverse()
        self.player.reset_flight()
        self.assertIsNone(self.player.pending_flight_turn)


if __name__ == "__main__":
    unittest.main()
