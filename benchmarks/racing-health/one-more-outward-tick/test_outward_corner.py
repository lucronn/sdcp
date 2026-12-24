"""Check mirrored turns, committed moves, damaged-car fill and panel bounds."""

import unittest
from types import SimpleNamespace
from agent import extend_corner_turn


class OutwardCornerTests(unittest.TestCase):
    def turn(
        self,
        x=128,
        y=214,
        fill=0.31,
        moves=(2, 4, 4, 4),
        marks=((121, 157, 137, 169),),
        queued=(),
        speed=7.5,
    ):
        obs = SimpleNamespace(frame=40, info={"grid_frames": 4}, program=queued)
        return tuple(extend_corner_turn(moves, marks, (x, y, fill), obs, speed))

    def test_committed_tick_and_mirror(self):
        def tap(key):
            return [{"start_frame": 43, "end_frame": 44, "keys": [key]}]

        self.assertEqual(self.turn(queued=tap("ArrowRight")), (2, 2, 4, 4))
        self.assertEqual(
            self.turn(
                x=128,
                moves=(1, 4, 4, 4),
                marks=((119, 157, 135, 169),),
                queued=tap("ArrowLeft"),
            ),
            (1, 1, 4, 4),
        )
        self.assertEqual(self.turn(), (2, 4, 4, 4))

    def test_no_edge_no_change(self):
        for options in (
            {"marks": ()},
            {"fill": 0.8},
            {"fill": 0.0},
            {"moves": (2, 4, 2, 4)},
            {"x": 241},
            {"y": 238},
            {"marks": ((121, 45, 137, 58),)},
        ):
            with self.subTest(options=options):
                self.assertEqual(
                    self.turn(**options), options.get("moves", (2, 4, 4, 4))
                )
