import unittest
from types import SimpleNamespace
from unittest.mock import patch

from agent import PaidExitLoop


class PaidCycleTests(unittest.TestCase):
    def setUp(self):
        self.walk = PaidExitLoop()

    def observe(self, index, pos, fuel, last=None, *, floor=2, food=4, stairs=5,
                changes=None, tiles=None, view=None):
        self.board = list("#.....".ljust(600, "#"))
        self.board[pos] = "@"
        self.board[stairs] = ">"
        for cell, value in (tiles or {}).items():
            self.board[cell] = value
        frame = 80 + index * 4
        receipt = dict(frame=frame, run_frame=frame-3, received_frame=frame-1,
                       tool="press_key" if last else "skip", ok=True)
        receipt.update(changes or {})
        info = dict(fps=20, grid_frames=4, width=1600, height=1000, remaining_s=50)
        info.update(view or {})
        obs = SimpleNamespace(frame=frame, elapsed_s=frame/20, info=info, last_action=receipt)
        hud = dict(battery=fuel, floor=floor, nutrients=food, score=floor*food)
        self.walk.observe(obs, self.board, hud, last)

    def cycle(self, *, charge=44, change=None, **kwargs):
        self.walk = PaidExitLoop()
        for i in range(9):
            origin = 3 if i // 2 % 2 == 0 else 2
            last = None
            if i % 2:
                last = "ArrowLeft" if origin == 3 else "ArrowRight"
            options = dict(kwargs)
            if change and i == change[0]:
                options.update(change[1])
            self.observe(i, origin, charge - i // 2, last, **options)

    def choice(self, proposed="ArrowLeft"):
        return self.walk.redirect(self.board, self.board.index("@"), self.board.index(">"), proposed)

    def test_confirmed_exit_step_and_rechecked_landing(self):
        self.cycle()
        self.assertEqual(self.choice(), "ArrowRight")
        self.observe(9, 3, 40, "ArrowRight")
        self.assertIsNone(self.choice())
        self.observe(10, 4, 39)
        self.assertEqual(self.choice(), "ArrowRight")

    def test_an_ordinary_departure_cannot_force_a_followup(self):
        self.cycle()
        self.assertIsNone(self.choice("ArrowRight"))
        self.observe(9, 3, 40, "ArrowRight")
        self.observe(10, 4, 39)
        self.assertIsNone(self.choice())

    def test_adjacent_stair_and_repeated_step(self):
        self.cycle(stairs=4)
        self.assertIsNone(self.choice("ArrowRight"))
        self.assertEqual(self.choice(), "ArrowRight")

    def test_an_incomplete_trip_or_changed_key_is_not_a_cycle(self):
        self.cycle()
        self.observe(9, 3, 40, "ArrowRight")
        self.observe(10, 2, 39)
        self.assertIsNone(self.choice("ArrowRight"))
        for i in range(1, 9):
            self.cycle(change=(i, dict(changes={"ok": False})))
            self.assertIsNone(self.choice())

    def test_changed_or_untrusted_observation_discards_history(self):
        for details in (dict(view={"remaining_s": 5}), dict(view={"width": 900}),
                        dict(view={"grid_frames": 3}), dict(view={"fps": 10}), dict(food=6),
                        dict(stairs=4), dict(tiles={1: "#"}), dict(tiles={1: "?"}),
                        dict(tiles={1: "b"}), dict(tiles={2: "f"})):
            with self.subTest(details=details):
                self.cycle(change=(4, details))
                self.assertIsNone(self.choice())

    def test_bad_receipts(self):
        for change in (dict(refused=True), dict(dropped=True), dict(notice="busy"), dict(error="fail"),
                       dict(replaced=True), dict(received_frame=120), dict(run_frame=88),
                       dict(tool="skip"), dict(frame=96)):
            with self.subTest(change=change):
                self.cycle(change=(3, dict(changes=change)))
                self.assertIsNone(self.choice())

    def test_keep_food_ties_distant_stairs_and_low_charge_policy(self):
        for details in (dict(food=2), dict(food=1), dict(charge=28), dict(stairs=6)):
            self.cycle(**details)
            self.assertIsNone(self.choice())

    def test_charge_plan_must_agree(self):
        self.cycle()
        with patch("agent.dungeon_charge_plan", return_value=(38, "ArrowLeft", None)):
            self.assertIsNone(self.choice())

    def test_an_adjacent_pickup_ends_the_diversion(self):
        for item in ("b", "f"):
            self.cycle(tiles={4: item})
            self.assertIsNone(self.choice())
        self.cycle()
        self.assertEqual(self.choice(), "ArrowRight")
        self.observe(9, 3, 40, "ArrowRight")
        self.observe(10, 4, 39, tiles={3: "f"})
        self.assertIsNone(self.choice())

    def test_failed_landing_cancels_the_followup(self):
        self.cycle()
        self.assertEqual(self.choice(), "ArrowRight")
        self.observe(9, 3, 40, "ArrowRight")
        self.observe(10, 4, 38)
        self.assertIsNone(self.choice())
