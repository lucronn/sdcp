"""Check measured road motion when fixed paint obscures a vehicle edge."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

import numpy as np


def picture(upper=100, lower=100, middle=100, paint=True):
    """A road at y=32 with independently positioned sides of a 46-pixel vehicle."""
    image = np.full((64, 300, 3), 45, dtype=np.int16)
    if paint:
        image[26:39, 76:104] = 165
    for rows, left in ((slice(17, 24), upper), (slice(24, 41), middle), (slice(41, 48), lower)):
        if left is not None:
            image[rows, left:left + 46] = (175, 60, 90)
    return image


class Strips(unittest.TestCase):
    def test_painted_edge_in_both_directions(self):
        for shift in (-5, 5):
            with self.subTest(shift=shift):
                x = 100 + shift
                lane = traffic_lane(picture(), picture(x, x, x), 32, 50, .125)
                self.assertIsNotNone(lane)
                self.assertEqual(lane.speed, shift / .125)
                self.assertEqual(lane.spans, [(0, 76), (x + 46, 300)])

    def test_preserve_center_when_supported(self):
        lane = traffic_lane(picture(paint=False), picture(95, 95, 105, False), 32, 50, .25)
        self.assertIsNotNone(lane)
        self.assertEqual(lane.speed, 20)
        self.assertEqual(lane.spans, [(0, 105), (151, 300)])

    def test_clearance_uses_widest_extent(self):
        lane = traffic_lane(picture(103), picture(98, 95, 95), 32, 50, .15)
        self.assertIsNotNone(lane)
        self.assertEqual(lane.spans, [(0, 76), (144, 300)])
        self.assertEqual(road_window([lane], 157, 15, .2, .05, 0), (0, False))
        self.assertEqual(road_window([lane], 170, 15, .2, .05, 0), (1, True))

    def test_stationary_or_missing_side(self):
        for now in (picture(), picture(95, 100, 95), picture(None, 95, 95)):
            self.assertIsNone(traffic_lane(picture(), now, 32, 50, .15))

    def test_conflicting_motion(self):
        for upper, lower, middle in ((95, 105, 95), (95, 92, 95), (95, 95, 105)):
            with self.subTest(upper=upper, lower=lower, middle=middle):
                self.assertIsNone(traffic_lane(picture(), picture(upper, lower, middle), 32, 50, .15))

    def test_different_objects_moving_together(self):
        self.assertIsNone(traffic_lane(picture(120), picture(115, 95, 95), 32, 50, .15))
        self.assertIsNone(traffic_lane(picture(middle=None), picture(95, 95, None), 32, 50, .15))

    def test_clipped_single_edge(self):
        self.assertIsNone(traffic_lane(picture(270, 270, 270), picture(265, 265, 265), 32, 50, .15))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from moving_lanes import road_window, traffic_lane

    result = unittest.main(argv=["strips"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 7 and not result.skipped
    if passed:
        pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
                for name in ("agent.py", "moving_lanes.py")}
        with args.output.open("x") as stream:
            print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
    sys.exit(0 if passed else 1)
