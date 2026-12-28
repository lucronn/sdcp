"""Exercise the extracted player on low-charge routes and ambiguous transitions."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import agent


def request(frame, tool="skip", **amend):
    return SimpleNamespace(
        frame=frame, elapsed_s=frame / 20, image=f"image-{frame}".encode(),
        info=dict(width=1600, height=1000, grid_frames=4, fps=20, remaining_s=90 - frame / 20),
        last_action=dict(dict(tool=tool, ok=True, frame=frame, run_frame=frame - 3,
                              received_frame=frame - 3), **amend),
        program_left_s=0.,
    )


def grid(origin=310, pickup=340, stairs=339):
    cells = list("#" * 600)
    for row in range(6, 14):
        for col in range(6, 16):
            cells[row * 30 + col] = "."
    cells[origin], cells[pickup], cells[stairs] = "@", "b", ">"
    return cells


def landed():
    cells = grid()
    cells[310], cells[340] = ".", "@"
    return cells


def counters(charge=10):
    return dict(floor=4, nutrients=8, score=32, battery=charge)


class BatteryExitTests(unittest.TestCase):
    def choose(self, *, board=None, origin=310, frame=None, proposal="ArrowUp", charge=5, food=8):
        return agent.BatteryExit.plan(frame or request(100), board or grid(), (4, origin, food, charge), proposal)

    def test_routes_in_all_directions(self):
        for middle, exit_cell, proposal, pickup, stair in (
            (340, 339, "Up", "Down", "Left"),
            (280, 281, "Down", "Up", "Right"),
            (309, 339, "Right", "Left", "Down"),
            (311, 281, "Left", "Right", "Up"),
        ):
            board = grid(310, middle, exit_cell)
            step = self.choose(board=board, proposal="Arrow" + proposal)
            self.assertEqual(step.key, "Arrow" + pickup)
            board[310], board[middle] = ".", "@"
            self.assertEqual(step.follow(request(104, "press_key"), board, counters()), "Arrow" + stair)

    def test_wait_for_actual_credit_and_player(self):
        step = self.choose()
        self.assertEqual(step.follow(request(104, "press_key"), grid(), counters(5)), "skip")
        self.assertEqual(step.follow(request(108), landed(), counters()), "ArrowLeft")
        self.assertIsNone(self.choose().follow(request(108), landed(), counters()))

    def test_no_stale_or_failed_receipt(self):
        for change in ({"ok": False}, {"notice": "late"}, {"replaced": True}, {"dropped": [1]},
                       {"error": "missing"}, {"run_frame": 100}, {"received_frame": 108}):
            self.assertIsNone(self.choose().follow(request(104, "press_key", **change), landed(), counters()))
        self.assertIsNone(self.choose().follow(request(104, "skip"), landed(), counters()))
        self.assertIsNone(self.choose().follow(request(4, "press_key"), landed(), counters()))
        step = self.choose()
        self.assertEqual(step.follow(request(104, "press_key"), grid(), counters(5)), "skip")
        self.assertIsNone(step.follow(request(108, "press_key"), landed(), counters()))

    def test_key_still_held_on_application_frame(self):
        for cells, hud in ((grid(), counters(5)), (landed(), counters())):
            step = self.choose()
            start = request(104, "press_key")
            start.program_left_s = .1
            start.held = {"keys": ["ArrowDown"], "buttons": []}
            self.assertEqual(step.follow(start, cells, hud), "skip")
            self.assertEqual(step.follow(request(108), landed(), counters()), "ArrowLeft")
            start.held["keys"] = ["ArrowRight"]
            self.assertIsNone(self.choose().follow(start, cells, hud))

    def test_changed_or_missing_hud(self):
        for hud in ({}, counters(9), counters(11), dict(counters(), floor=5, score=40),
                    dict(counters(), nutrients=9, score=36), dict(counters(), score=33)):
            self.assertIsNone(self.choose().follow(request(104, "press_key"), landed(), hud))
        self.assertIsNone(self.choose().follow(request(104, "press_key"), grid(), counters()))

    def test_changed_or_unreadable_terrain(self):
        for cell, marker in ((339, "."), (310, "#"), (308, "b"), (308, "?"), (308, "@"), (311, ">")):
            after = landed()
            after[cell] = marker
            self.assertIsNone(self.choose().follow(request(104, "press_key"), after, counters()))
        self.assertIsNone(self.choose(board=grid(stairs=337)))
        wrap = grid(299, 300, 330)
        wrap[269] = "."
        self.assertIsNone(self.choose(board=wrap, origin=299))

    def test_leave_productive_or_ambiguous_moves_alone(self):
        for cell, marker in ((280, "f"), (280, "#"), (310, "."), (311, "b"), (311, "f"),
                             (250, "f"), (220, "f")):
            board = grid()
            board[cell] = marker
            self.assertIsNone(self.choose(board=board), (cell, marker))
        for charge in (1, 8, 25):
            self.assertIsNone(self.choose(charge=charge))
        for food in (3, 4):
            self.assertIsNone(self.choose(food=food))
        self.assertIsNone(self.choose(proposal="ArrowDown"))
        self.assertIsNone(self.choose(proposal=None))

    def test_preserve_deadline_and_program(self):
        for change in ({"remaining_s": 4}, {"width": 480}, {"grid_frames": 3}, {"fps": 10}):
            obs = request(100)
            obs.info.update(change)
            self.assertIsNone(self.choose(frame=obs))
        obs = request(100)
        obs.program_left_s = .2
        self.assertIsNone(self.choose(frame=obs))
        self.assertIsNone(self.choose(frame=request(100, dropped=[{"code": "reload"}])))

    def test_step_handoff_and_lost_confirmation(self):
        for ok in (True, False):
            nav = agent.DungeonNavigator()
            nav.room_memory.frame = 96
            with patch("agent.dungeon_scene", return_value=(grid(), counters(5))) as camera, \
                    patch.object(nav.chase, "decide", return_value="ArrowUp"), \
                    patch.object(agent, "bloom_parity_move", return_value="ArrowUp"), \
                    patch.object(agent, "bank_adjacent_stairs", side_effect=lambda *a: a[-1]):
                first = nav.step(request(100))
                self.assertEqual(first.params, {"key": "ArrowDown"})
                self.assertIsNotNone(nav.battery_exit)
                self.assertIsNone(nav.corridor)
                self.assertEqual(nav.step(request(104, "press_key", ok=ok)).tool, "skip")
                self.assertEqual(nav.battery_exit is not None, ok)
                camera.return_value = landed(), counters()
                step = nav.step(request(108))
                self.assertEqual(step.params["key"], "ArrowLeft" if ok else "ArrowUp")
                self.assertIsNone(nav.battery_exit)
