import unittest
from unittest.mock import patch

from cave_excavation import Dig, Seen


class CaveDigHistoryTest(unittest.TestCase):
    def run_packet(self, *, history=None, run=21, before=(None, 11, ()), size=(1600, 900), dropped=False):
        click = Seen(20, b"start", 10)
        dig = Dig((428, 316), "hard", (1600, 900), click, 1.0, 4, 20, 1.0)
        packet = dict(frame=24, elapsed_s=1.2, fps=20, grid_frames=4, image=b"now",
                      frames=history if history is not None else [(1.15, b"previous"), (1.2, b"now")],
                      last_action=dict(frame=24, tool="click", ok=True, run_frame=run, received_frame=run, dropped=dropped))
        with patch("cave_excavation.picture_size", return_value=size), patch(
            "cave_excavation.read_block", side_effect=lambda jpeg, _: (None, 11, ()) if jpeg == b"now" else before
        ):
            return dig.advance(packet, "move", (1600, 900))

    def test_two_frames_before_the_next_order(self):
        outcome, proof = self.run_packet()
        self.assertEqual(outcome, "excavated")
        self.assertEqual([(p.frame, p.jpeg, p.stone) for p in proof],
                         [(20, b"start", 10), (23, b"previous", 11), (24, b"now", 11)])

    def test_failures_do_not_confirm(self):
        for choices in (
            dict(run=23), dict(dropped=True), dict(size=(960,540)), dict(before=("hard", 11, ("hard",)*4)),
            dict(before=(None, 10, ())), dict(before=(None, None, ())),
            dict(history=[(1.10, b"previous"), (1.2, b"now")]),
            dict(history=[(1.15, b"previous"), (1.2, b"another image")]),
            dict(history=[(1.15, b"previous"), (1.15, b"now")]), dict(history=[()]), dict(history=[]),
        ):
            with self.subTest(choices=choices):
                self.assertEqual(self.run_packet(**choices), ("unverified", ()))
