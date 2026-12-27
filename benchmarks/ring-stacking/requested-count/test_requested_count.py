"""Exercise setup with a delayed painting, a missed click and changes of count."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ring_stack import Board, RingStack, requested_count


def resting(n):
    return Board((0,) * n, 0, None, (70, 90))


def observation(frame, tool="click", ok=True):
    return SimpleNamespace(
        frame=frame, image=str(frame).encode(),
        last_action=dict(tool=tool, ok=ok, frame=frame, received_frame=frame-3, run_frame=frame-3),
    )


class RequestedCountTests(unittest.TestCase):
    def test_sizes_in_rules(self):
        self.assertIsNone(requested_count("Move one ring at a time."))
        self.assertEqual(requested_count("Start with FOUR rings."), 4)
        self.assertEqual(requested_count("Move the five-ring stack to peg 3."), 5)
        self.assertEqual(requested_count("Please select 6 disks."), 6)
        self.assertEqual(requested_count("Ten discs. Move one disc at a time."), 10)

    def test_wait_for_each_increment_even_after_the_key_retry_interval(self):
        player = RingStack("Start with five rings.")
        with patch("ring_stack.read_board", side_effect=[
            resting(3), resting(3), resting(3), resting(4), resting(4), resting(5)
        ]):
            click = ("click", {"x": 70, "y": 90})
            self.assertEqual(player.decide(observation(4)), click)
            self.assertEqual(player.decide(observation(8)), ("skip", {}))
            self.assertEqual(player.decide(observation(28, "skip")), ("skip", {}))
            self.assertEqual(player.decide(observation(32, "skip")), click)
            self.assertEqual(player.decide(observation(36)), ("skip", {}))
            self.assertEqual(player.decide(observation(40, "skip")), ("press_key", {"key": "Space"}))

    def test_refused_setup_click_can_retry(self):
        player = RingStack("Start with 6 discs.")
        with patch("ring_stack.read_board", return_value=resting(3)):
            click = player.decide(observation(4))
            self.assertEqual(click[0], "click")
            self.assertEqual(player.decide(observation(8, ok=False)), ("skip", {}))
            self.assertEqual(player.decide(observation(12, "skip")), click)

    def test_missing_or_impossible_size_change(self):
        player = RingStack("Start with five rings.")
        with patch("ring_stack.read_board", side_effect=[resting(3), None, resting(5), resting(6)]):
            self.assertEqual(player.decide(observation(4))[0], "click")
            for frame in (8, 12, 16):
                self.assertEqual(player.decide(observation(frame)), ("skip", {}))

    def test_unusable_setup_does_not_send_controls(self):
        for goal, board in [
            ("Choose four rings or five rings", resting(3)),
            ("Set up 11 discs", resting(3)),
            ("Start with 4 rings", resting(5)),
            ("Use five disks", Board((0, 0, 0), 0, None, None)),
            ("Use five disks", Board((0, 0, 0), 0, 0, (70, 90))),
            ("Use five disks", Board((1, 0, 0), 1, None, (70, 90))),
        ]:
            with self.subTest(goal=goal, board=board), patch("ring_stack.read_board", return_value=board):
                self.assertEqual(RingStack(goal).decide(observation(4)), ("skip", {}))

    def test_never_resize_after_starting(self):
        player = RingStack("Use five rings")
        with patch("ring_stack.read_board", side_effect=[resting(5), resting(4)]):
            self.assertEqual(player.decide(observation(4))[0], "press_key")
            self.assertEqual(player.decide(observation(8, "press_key")), ("skip", {}))
