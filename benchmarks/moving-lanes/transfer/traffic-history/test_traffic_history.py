"""Exercise optical history boundaries without a game title or future frames."""
from types import SimpleNamespace
import unittest
import numpy as np
from moving_lanes import TrafficHistory


class PeriodHistoryTests(unittest.TestCase):
    def test_visibility_mask_exactly_seventy_percent_and_padding(self):
        rng = np.random.default_rng(3127)
        # 30 sampled columns plus the original three-pixel margins.
        w = 96
        history = TrafficHistory()
        values = rng.integers(0,2,(3,2,w),dtype=np.uint8).astype(bool)
        seen = np.zeros((2,w),bool)
        sampled=seen[:,3:-3:3]
        sampled[:,:21]=True
        self.assertEqual(sampled.shape,(2,30))
        for i in range(25):
            history.record(i*.2,SimpleNamespace(strips=values[i%3],visible=seen))
        # The established matcher leaves five pictures between the compared ends.
        self.assertAlmostEqual(history.repeated(0,.2),1.2)
        less=seen.copy()
        less[:,3]=False
        history.record(5.,SimpleNamespace(strips=values[25%3],visible=less))
        self.assertIsNone(history.repeated(0,.2))

    def test_history_bound_and_new_board_reset(self):
        history=TrafficHistory()
        rng=np.random.default_rng(621)
        for i in range(245):
            rows=rng.integers(0,2,(3,104),dtype=np.uint8).astype(bool)
            board=SimpleNamespace(strips=rows,visible=np.ones_like(rows))
            history.record(.2*i,board)
        self.assertEqual(len(history.cameras),240)
        history.record(0.,board)
        self.assertEqual(len(history.cameras),1)
        history.record(1.,SimpleNamespace(strips=rows[:,:-1],visible=np.ones_like(rows[:,:-1])))
        self.assertEqual(len(history.cameras),1)
        self.assertIsNone(history.repeated(0,.2))
