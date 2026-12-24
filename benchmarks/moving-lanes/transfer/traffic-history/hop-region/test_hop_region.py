"""Check camera reuse, fallback pixels and exact traffic-period boundaries."""
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from moving_lanes import CrossingClock, TrafficHistory, half_image, hop_band


class HopRegionTests(unittest.TestCase):
    def test_same_decision_pixel_view_and_ineligible_jpeg_use_the_original_band(self):
        rng=np.random.default_rng(7152)
        img=Image.fromarray(rng.integers(0,256,(41,53,3),dtype=np.uint8))
        box=(3,4,16,17)
        for fmt in ('JPEG','PNG'):
            out=BytesIO()
            img.save(out,format=fmt)
            data=out.getvalue()
            rgb=half_image(data)
            expected=rgb[4:17,3:16]
            self.assertTrue(np.shares_memory(hop_band(rgb,None,box),rgb))
            for dimensions in (None,(70,58),img.size):
                with patch('moving_lanes.read_rectangle',return_value=None):
                    np.testing.assert_array_equal(hop_band(data,dimensions,box),expected)

    def test_clock_reuses_only_identical_delivered_bytes(self):
        clock=CrossingClock()
        samples=[]
        class Court:
            def vertical_progress(self,picture,row,x,dy):
                samples.append(picture)
                return None
        clock.pending=(1.,2,3.,-1)
        saved=np.zeros((4,4,3),np.int16)
        clock.observe(Court(),[(1.05,b'earlier'),(1.10,b'different'),(1.15,b'latest')],.4,
                      decoded=((b'earlier',saved),(b'unrelated',saved)))
        self.assertIs(samples[0],saved)
        self.assertEqual(samples[1:],[b'different',b'latest'])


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
