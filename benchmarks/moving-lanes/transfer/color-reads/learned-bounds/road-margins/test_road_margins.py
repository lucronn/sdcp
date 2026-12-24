"""Compare route margins with the lane geometry used by the scalar planner."""
import unittest
from unittest.mock import patch

from moving_lanes import Lane, RoadMargins, road_margin_reader


def scalar(lanes, frontier, origin, pitch, times):
    start, enter, leave, begins, finishes, wait_end, hop_end = times
    result = []
    for row, column in frontier:
        x = origin + column * pitch
        lane = lanes[row]
        approach = lane.clearance(x, start, leave)
        up = min(approach, lanes[row-1].clearance(x, enter, hop_end))
        wait = lane.clearance(x, start, wait_end)
        horizontal = []
        for target in (x-pitch, x+pitch):
            horizontal.append(min(lane.clearance(x, start, begins),
                                  lane.swept_clearance(x, begins, target, finishes),
                                  lane.clearance(target, finishes, hop_end)))
        result.append([approach, up, wait, *horizontal])
    return result


class RoadMarginTests(unittest.TestCase):
    def test_fractional_speed_empty_spans_and_both_directions(self):
        native = road_margin_reader()
        if native is None:
            # The portable notebook can be installed without a native compiler.
            return
        lanes = [Lane("bank",0,[(0,217)]),Lane("road",-17.43,[]),
                 Lane("road",21.676,[(1.5,18),(20,54),(68.5,119.7)]),
                 Lane("road",-38.25,[(-105,25.5),(60,93)])]
        geometry = RoadMargins(native, lanes)
        positions = [(r,c) for r in (1,2,3) for c in range(-3,5)]
        for start in (0.,.2,1.6,19*.2):
            times = (start,start+.1,start+.15,start+.05,start+.2,start+.2,start+.4)
            self.assertEqual(geometry.read(positions,102.6,18.52,times),
                             scalar(lanes,positions,102.6,18.52,times))
        self.assertIsNone(geometry.read([],90,20,times))

    def test_unsupported_geometry_uses_scalar_search(self):
        from types import SimpleNamespace
        from moving_lanes import road_to_pavement
        board = SimpleNamespace(x=49., pitch=14., width=108, row=3, divider=1)
        lanes = [Lane("bank",0,[(0,108)]) for _ in range(4)]
        with patch("moving_lanes.road_margin_reader", return_value=None):
            original = road_to_pavement(board,lanes,.20,.08,.05)
        with patch("moving_lanes.road_margin_reader",return_value=lambda *args:0):
            self.assertEqual(road_to_pavement(board,lanes,.20,.08,.05),original)
        self.assertEqual(original,(-1,0))
