"""Check the visible pair, its stored route and the competing claims on the car's fill."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image, ImageDraw

import agent


class PairedRefillTests(unittest.TestCase):
    def board(self, boxes=()):
        mask = Image.new("L", (256, 256))
        for l, t, r, b in boxes:
            ImageDraw.Draw(mask).rectangle((l, t, r - 1, b - 1), fill=255)
        return mask

    def test_pair_requires_scroll_and_two_distinct_matching_squares(self):
        lower = (170, 65, 178, 73)
        upper = (169, 12, 177, 20)
        previous = self.board([(170, 35, 178, 43)])
        pair = lambda boxes, old: agent.moving_refill_pair(
            self.board(boxes), old, 7.5, 4, 127.5
        )
        self.assertEqual(pair([lower, upper], previous), (lower, upper))
        for boxes, old in (
            ([lower], previous),
            ([lower, upper], self.board()),
            ([lower, (169, 51, 177, 59)], previous),
            ([lower, (181, 12, 189, 20)], previous),
            ([lower, upper, (170, 2, 178, 10)], previous),
        ):
            self.assertIsNone(pair(boxes, old))

    def test_queue_both_pickups_and_return_share_the_same_budget(self):
        road = agent.RefillRoad(self.board(), 7.5)
        pair = ((168, 124, 176, 132), (171, 80, 179, 88))
        moves = bytes([2] * 8 + [3, 3])

        def check(credit, queue=bytes(4)):
            return agent.verify_refill_trip(
                road, pair, (128, 200, 0.3), queue, moves, 127.5, credit
            )

        self.assertEqual(check(8), ((128, 200), 8))
        self.assertIsNone(check(4))
        self.assertIsNone(check(8, bytes([1] * 4)))
        self.assertIsNone(
            agent.verify_refill_trip(
                road,
                (pair[0], (180, 45, 188, 53)),
                (128, 200, 0.3),
                bytes(4),
                moves,
                127.5,
                8,
            )
        )
        blocked = agent.RefillRoad(self.board([(163, 124, 164, 125)]), 7.5)
        self.assertIsNone(
            agent.verify_refill_trip(
                blocked, pair, (128, 200, 0.3), bytes(4), moves, 127.5, 8
            )
        )

    def test_final_reply_requires_a_pictured_clear_return(self):
        road = agent.RefillRoad(self.board(), 7.5)
        args = (road, 170, 150, 20, 0, 128, 4, 10)
        self.assertTrue(agent.refill_return_clear(*args, must_see=False))
        self.assertFalse(agent.refill_return_clear(*args, must_see=True))
        orange = agent.RefillRoad(self.board([(157, 99, 158, 100)]), 7.5)
        self.assertFalse(
            agent.refill_return_clear(
                orange, 170, 160, 7, 0, 128, 4, 10, must_see=False
            )
        )

    def test_pillow_and_numpy_check_the_same_fractional_footprints(self):
        mask = self.board([(99, 91, 100, 92)])
        with patch.object(agent, "np", None):
            plain = agent.RefillRoad(mask, 7.5)
        fast = agent.RefillRoad(mask, 7.5)
        for x in (6, 90, 99, 108, 110):
            for y in (8, 91, 97, 105, 108):
                self.assertIs(plain.clear(x, y, 1), fast.clear(x, y, 1))

    def test_stale_or_changed_queue_discards_a_remembered_route(self):
        mask = self.board()
        pair = ((168, 124, 176, 132), (171, 80, 179, 88))
        prior = (20, 4, (128, 200, 0.3), mask)
        scroll = agent.RaceScroll()
        scroll.refill_votes = 2
        scroll.pending = 7.5
        colors = SimpleNamespace(line=mask, pickups=mask, filled=mask)
        obs = SimpleNamespace(frame=20, program=[], info={"grid_frames": 4})
        for expected_frame, keys in ((16, bytes(4)), (20, bytes([2] * 4))):
            scroll.refill_trip = agent.RefillTrip(
                expected_frame, 7.5, *pair, b"\x02", (128, 200), keys, 5
            )
            with (
                patch.object(agent, "scoring_stripe_center", return_value=127.5),
                patch.object(agent, "moving_refill_pair", return_value=pair),
            ):
                self.assertIsNone(
                    agent.paired_refill_directions(
                        scroll, prior, colors, mask, (128, 200, 0.3), obs, 7.5
                    )
                )
            self.assertIsNone(scroll.refill_trip)

    def test_solver_counts_each_square_once_and_avoids_orange(self):
        pair = ((168, 124, 176, 132), (171, 80, 179, 88))
        road = agent.RefillRoad(self.board(), 7.5)
        path = agent.racing_pair_path(road, pair, (128, 200), 4, 127.5, 0, 8)
        self.assertTrue(path)
        self.assertIsNotNone(
            agent.verify_refill_trip(
                road, pair, (128, 200, 0.3), bytes(4), path, 127.5, 8
            )
        )
        self.assertFalse(agent.racing_pair_path(road, pair, (128, 200), 4, 127.5, 0, 0))
        self.assertFalse(
            agent.racing_pair_path(
                agent.RefillRoad(self.board([(148, 0, 159, 256)]), 7.5),
                pair,
                (128, 200),
                4,
                127.5,
                0,
                8,
            )
        )
