import unittest
from types import SimpleNamespace

from agent import MazeRoomMemory, RoomYield


class ChargeTradeoffTests(unittest.TestCase):
    def setUp(self):
        self.memory = MazeRoomMemory()
        self.low_cost = ((5, 10), True)
        self.high_cost = ((7, 7), False)
        self.current = ((9, 8), False)
        self.board = "@f>b" + "." * 596
        self.opening = (2, self.board)
        self.frame = 0

    def see(self, floor, food, charge, policy, *, board=None, gap=False):
        self.frame += 8 if gap else 4
        obs = SimpleNamespace(
            frame=self.frame,
            info={"grid_frames": 4},
            last_action={"ok": True, "frame": self.frame},
        )
        self.memory.observe(
            list(board or self.board),
            {
                "floor": floor,
                "nutrients": food,
                "battery": charge,
                "score": floor * food,
            },
            obs,
            policy,
            True,
        )

    def learn(self):
        self.see(1, 1, 49, self.low_cost)
        self.see(2, 5, 36, self.low_cost)
        self.see(3, 6, 37, self.low_cost)
        self.see(1, 1, 49, self.high_cost)
        self.see(2, 5, 37, self.high_cost)
        self.see(3, 7, 29, self.high_cost)

    def test_measured_reserve_mode_restored_for_one_room(self):
        self.learn()
        key = self.memory.reserves.opening_key(self.opening)
        self.memory.reserves.targets[key] = 43
        self.memory.reserves.targets[(3, key[1])] = 25
        self.see(1, 1, 49, self.current)
        self.see(2, 9, 37, self.current)
        self.assertEqual(self.memory.override, self.low_cost)
        self.assertIsNone(self.memory.reserves.target)
        self.assertEqual(self.memory.reserves.targets[key], 43)
        self.see(3, 10, 38, self.current)
        self.assertEqual(self.memory.reserves.target, 25)

    def test_no_selection_without_learned_shortfall_and_matching_entrance(self):
        for mode in ("no target", "low target", "shifted", "different board", "gap"):
            with self.subTest(mode=mode):
                self.setUp()
                self.learn()
                if mode != "no target":
                    self.memory.reserves.targets[
                        self.memory.reserves.opening_key(self.opening)
                    ] = 29 if mode == "low target" else 43
                self.see(1, 1, 49, self.current)
                self.see(
                    2,
                    9,
                    45 if mode == "shifted" else 37,
                    self.current,
                    board=self.board.replace("b", ".")
                    if mode == "different board"
                    else self.board,
                    gap=mode == "gap",
                )
                self.assertIsNone(self.memory.override)

    def test_require_a_distinct_comparable_visit_and_six_charge_for_one_food(self):
        saver = RoomYield(self.low_cost, 36, 1, 1)
        for other in (
            RoomYield(self.low_cost, 37, 2, -8),
            RoomYield(self.high_cost, 28, 2, -8),
            RoomYield(self.high_cost, 37, 2, -4),
            RoomYield(self.high_cost, 37, 3, -8),
        ):
            self.assertFalse(saver.saves_a_battery(other, 37, 43))
        self.assertTrue(
            saver.saves_a_battery(RoomYield(self.high_cost, 37, 2, -5), 37, 43)
        )
        self.assertFalse(
            RoomYield(self.low_cost, 36, 0, 1).saves_a_battery(
                RoomYield(self.high_cost, 37, 1, -8), 37, 43
            )
        )


if __name__ == "__main__":
    unittest.main()
