import unittest
from types import SimpleNamespace

from flap_flight import FlapArc
from flap_flight import FlightMark
from agent import component_boxes
import numpy as np


class FallMeasurementTests(unittest.TestCase):
    def test_recovery_needs_one_visible_matching_patch(self):
        scene = np.zeros((100, 80, 3), dtype=np.int16)
        sky = scene[:, :1].copy()
        scene[40:49, 24:34] = (210, 155, 50)
        mark = FlightMark()
        mark.learn(scene, sky, 28, 44, 14, 12)
        self.assertIsNone(mark.find(scene, component_boxes))
        mark.learn(scene, sky, 28, 44, 14, 12)
        # White scenery touches the colored area. Both are one outer outline.
        scene[40:50, 34:60] = 240
        self.assertEqual(mark.find(scene, component_boxes), (29, 44.5, 14, 12))
        scene[55:64, 24:34] = (210, 155, 50)
        self.assertIsNone(mark.find(scene, component_boxes))
        scene[55:64, 24:34] = 0
        self.assertIsNone(mark.find(scene, component_boxes))

    def test_equal_spaced_samples_measure_acceleration_through_the_apex(self):
        arc = FlapArc()
        for frame, y in ((20, 106), (24, 99), (28, 100.5), (32, 111.5)):
            arc.measure_gravity(frame, 4, y)
        self.assertEqual(arc.gravity, .5625)
        arc.begin(32, 36)
        self.assertEqual(arc.gravity, .5625)
        self.assertEqual(arc.apex_samples, [])

    def test_interrupted_curve_and_unequal_changes_do_not_establish_gravity(self):
        for points in [
            [(20, 106), (24, 99), (32, 100.5), (36, 111.5)],
            [(20, 106), (24, 99), (28, 93), (32, 111.5)],
            [(20, 106), (24, 115), (28, 132), (32, 157)],
        ]:
            with self.subTest(points=points):
                arc = FlapArc()
                for frame, y in points:
                    arc.measure_gravity(frame, 4, y)
                self.assertIsNone(arc.gravity)

    def test_rejected_launch_never_supplies_measured_acceleration(self):
        arc = FlapArc()
        arc.begin(16, 20)
        for frame, y in ((20, 106), (24, 99), (28, 100.5), (32, 111.5)):
            arc.observe(SimpleNamespace(last_action={'tool': 'press_key', 'ok': False}),
                        frame, 4, 20, (40, y, 14, 12, 178, []), None)
        self.assertIsNone(arc.gravity)
