"""Check forward pockets, established fallback and delayed organizer turns."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import growing_trail as trail


SIZE = 9, 7
START = 3, 3
# Two free squares straight ahead. The single exit below connects to the outer area.
BODY = {START, (2, 3), (1, 3), (3, 2), (4, 2), (5, 2), (6, 3), (4, 4), (5, 4)}


def pick(occupied=BODY, *, length=9, tail=None):
    return trail.escape_turn(START, 0, occupied, SIZE, False, length, tail)


class EscapeTests(unittest.TestCase):
    def test_forward_is_clear_but_cannot_hold_the_body(self):
        self.assertEqual(pick(), 1)
        self.assertIsNone(pick(length=2))
        self.assertIsNone(pick(tail=(5, 3)))
        self.assertIsNone(pick(occupied=BODY - {(5, 4)}))

    def test_small_advantage_and_threshold(self):
        board = {(x, y) for x in range(9) for y in range(7)}
        free = {(4, 3), (5, 3), (3, 4), (3, 5), (2, 5), (1, 5), (1, 6)}
        self.assertIsNone(pick(occupied=board - free))
        self.assertEqual(pick(occupied=board - free - {(0, 6)}), 1)

    def test_blocked_and_heading_tie(self):
        self.assertEqual(pick(occupied=BODY | {(4, 3)}), 1)
        self.assertIsNone(pick(occupied=BODY | {(4, 3), (3, 4)}))
        self.assertEqual(pick(occupied={START, (2, 3), (4, 3)}), 1)
        self.assertIsNone(pick(occupied={START, (2, 3)}))

    def decide(self, delay, food=None, stale=False):
        player = trail.TrailPlayer(("D", "S", "A", "W"), False)
        player.grid = SimpleNamespace(xs=range(SIZE[0]), ys=range(SIZE[1]))
        player.stamp = .95
        if delay is not None:
            player.timing.samples.extend([delay, delay])
        obs = SimpleNamespace(image=b"test", frames=[(1., b"test")], elapsed_s=1.,
                              info={"fps": 20}, frame=20, last_action={})

        def observation(jpeg, boxes, now):
            player.moved = 0 if stale else now
            player.heading = 0
            player.head = (2, 3) if delay == 1 else START
            player.body = BODY - {START} if delay == 1 else BODY
            player.food = food
            player.timing.motion(0)

        with patch.object(player, "observe_picture", observation):
            return player.decide(obs, None)

    def test_delay_and_bound_key(self):
        for delay in (0, 1):
            self.assertEqual(self.decide(delay), ("press_key", {"key": "S"}))
        self.assertEqual(self.decide(None), trail.SKIP)
        self.assertEqual(self.decide(2), trail.SKIP)
        self.assertEqual(self.decide(1, stale=True), trail.SKIP)

    def test_reachable_food_uses_the_existing_planner(self):
        with patch.object(trail, "escape_turn", side_effect=AssertionError("changed ordinary route")):
            self.assertEqual(self.decide(0, food=(3, 5)), ("press_key", {"key": "S"}))
