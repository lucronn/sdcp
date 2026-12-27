"""Guard the single step between a visible harvest and the next route choice."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import agent


def line(tokens):
    board = list("#" * 600)
    board[124:124 + len(tokens)] = tokens
    return board


def observation(frame, tool="press_key", **ack):
    receipt = dict(ok=True, tool=tool, run_frame=frame - 3, received_frame=frame - 2, frame=frame)
    receipt.update(ack)
    info = dict(fps=20, grid_frames=4, width=1600, height=1000, remaining_s=round(30 - frame / 20, 2))
    return SimpleNamespace(info=info, frame=frame, elapsed_s=frame / 20, last_action=receipt,
                           image=str(frame).encode())


def counters(charge, food):
    return dict(floor=2, battery=charge, nutrients=food, score=food * 2)


class HarvestStepTests(unittest.TestCase):
    def plan(self, tokens="f@...>", charge=30, obs=None):
        board = line(tokens)
        state = (2, board.index("@"), 5, charge)
        return agent.HarvestWalk.plan(obs or observation(40), board, state, board.index("f"), 5)

    def turn(self, nav, obs, tokens, charge=30, food=5):
        with patch("agent.dungeon_scene", return_value=(line(tokens), counters(charge, food))):
            action = nav.step(obs)
            return action.params.get("key", action.tool)

    def test_handoff_when_a_flower_still_shows_after_credit(self):
        nav = agent.DungeonNavigator()
        self.assertEqual(self.turn(nav, observation(40), "f@...>"), "ArrowLeft")
        self.assertEqual(self.turn(nav, observation(44), "f@...>"), "ArrowRight")
        self.assertEqual(self.turn(nav, observation(48), "f@...>", 40, 6), "skip")
        self.assertTrue(nav.harvest_walk.credited)
        self.assertEqual(self.turn(nav, observation(52, "skip"), "..@..>", 39, 6), "ArrowRight")
        self.assertIsNone(nav.harvest_walk)
        self.assertIsNone(nav.harvest_order)

    def test_walk_into_cleared_square_at_charge_cap(self):
        step = self.plan("@f..>", charge=48)
        self.assertEqual(step.follow(observation(44), line("@f..>"), counters(48, 5)), "ArrowRight")
        self.assertEqual(step.follow(observation(48), line("@...>"), counters(49, 6)), "skip")
        self.assertEqual(step.follow(observation(52, "skip"), line(".@..>"), counters(48, 6)), "landed")

    def test_exclude_short_clocks_uncertain_tiles_nearby_flowers_and_unaffordable_exits(self):
        for tokens in ("f@b.>", "f@..f.>", "f@?>", "f@#..>", "f@>", "f@..>@", "f@..>>"):
            self.assertIsNone(self.plan(tokens), tokens)
        self.assertIsNone(self.plan(charge=15))
        for key, value in (("grid_frames", 3), ("fps", 30), ("width", 0), ("remaining_s", .6),
                           ("remaining_s", float("nan"))):
            obs = observation(40)
            obs.info[key] = value
            self.assertIsNone(self.plan(obs=obs))

    def test_reject_two_equal_directions_within_flower_range(self):
        board = line("f@........f")
        board[155:159] = list("...>")
        self.assertIsNone(agent.HarvestWalk.plan(observation(40), board, (2, 125, 5, 30), 124, 5))

    def test_bad_receipts_or_changed_view_preserve_the_wait(self):
        for obs in (observation(44, "skip"), observation(44, dropped=True), observation(44, run_frame=40),
                    observation(44, received_frame=45), observation(44, refused=True), observation(48)):
            self.assertIsNone(self.plan().follow(obs, line("f@...>"), counters(30, 5)))
        obs = observation(44)
        obs.info["height"] = 900
        self.assertIsNone(self.plan().follow(obs, line("f@...>"), counters(30, 5)))
        self.assertIsNone(self.plan().follow(observation(44), line("f@..b>"), counters(30, 5)))
        self.assertIsNone(self.plan().follow(observation(44), line("f@...>"), counters(29, 5)))

    def test_neither_food_nor_charge_alone_proves_a_catch(self):
        for hud in (counters(30, 6), counters(40, 5), counters(39, 6), dict(counters(40, 6), score=10)):
            step = self.plan()
            self.assertEqual(step.follow(observation(44), line("f@...>"), counters(30, 5)), "ArrowRight")
            self.assertIsNone(step.follow(observation(48), line("f@...>"), hud))
            self.assertFalse(step.credited)

    def test_discard_a_missed_landing_and_resume_on_fresh_evidence(self):
        nav = agent.DungeonNavigator()
        for frame in (40, 44):
            self.turn(nav, observation(frame), "f@...>")
        self.assertEqual(self.turn(nav, observation(48), "f@...>", 40, 6), "skip")
        self.assertEqual(self.turn(nav, observation(52, "skip"), ".@...>", 40, 6), "skip")
        self.assertIsNone(nav.harvest_walk)
        self.assertIsNone(nav.pending_move)
        self.assertEqual(self.turn(nav, observation(56, "skip"), ".@...>", 40, 6), "ArrowRight")

    def test_keep_normal_timing_on_retries(self):
        for trials in ("trials", "charge_trials"):
            nav = agent.DungeonNavigator()
            getattr(nav, trials)[nav.setting] = 6
            self.assertEqual(self.turn(nav, observation(40), "f@...>"), "ArrowLeft")
            self.assertEqual(self.turn(nav, observation(44), "f@...>"), "skip")
            self.assertIsNone(nav.harvest_walk)
