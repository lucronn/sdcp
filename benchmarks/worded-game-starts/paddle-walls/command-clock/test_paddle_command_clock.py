import unittest
from types import SimpleNamespace

from paddle import Shape, StrokeClock


class StrokeClockTests(unittest.TestCase):
    def setUp(self):
        self.clock = StrokeClock()
        self.keys = ("ArrowLeft", "ArrowRight")

    def grid(self, tick, x, request=None, held=(), **receipt):
        obs = SimpleNamespace(frame=tick, info={"grid_frames": 4},
                              held={"keys": held}, last_action=receipt)
        return self.clock.next_center(obs, Shape(x, 100, 20, 5), (20, 160), self.keys, request)

    def test_picture_precedes_newly_accepted_reversal(self):
        right = (60, 1, .2, 4)
        predicted = self.grid(8, 60, right, ["ArrowRight"], tool="hold_keys", ok=True)
        self.assertEqual(predicted, 60)  # Missing frame acknowledgement.
        predicted = self.grid(8, 60, right, ["ArrowRight"], tool="hold_keys", ok=True, frame=8)
        self.assertEqual(predicted, 72)
        self.assertIsNone(self.clock.speed)
        target = self.grid(12, 80, (60, -1, .1, 8), ["ArrowLeft"], tool="hold_keys", ok=True, frame=12)
        self.assertEqual(self.clock.speed,100)
        self.assertEqual(target,70)

    def test_clipped_elapsed_and_replaced_strokes_cannot_calibrate(self):
        for frame, center in ((12,150),(16,95)):
            self.clock.active=8,130,1,.2,(20,160)
            self.grid(frame,center)
            self.assertIsNone(self.clock.speed)
        center = self.grid(8, 70, (60, 1, .2, 4), ["ArrowRight"],
                           frame=8, tool="hold_keys", ok=True, replaced=True)
        self.assertEqual(center,70)
        self.assertIsNone(self.clock.active)
