import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw

import agent
from mask_windows import route_layers


class RacingGeometryTest(unittest.TestCase):
    def test_order_and_clipping_match_direct_construction(self):
        for y in (8, 139, 140, 220, 242, 249):
            for speed in (6, 9, 9.5, 10.125):
                for cadence in (1, 4, 8):
                    ys, start, shifts, queried, prices = agent.racing_row_geometry(y, speed, cadence, 26, 6)
                    direct = tuple(py for py in range(y-156, y+157, 6) if min(y,140)<=py<=max(y,242))
                    shift = tuple(round(speed*(cadence+i)) for i in range(27))
                    self.assertEqual((ys, start, shifts), (direct, direct.index(y), shift))
                    layers = tuple(py-d for d in shift[1:] for py in direct)
                    self.assertEqual(route_layers(ys, shifts[1:]), layers)
                    self.assertEqual(queried, tuple(sorted(set(layers))))
                    self.assertEqual(prices, tuple(.008*abs(py-242) if speed>9 else .0007*abs(py-221) for py in direct))

    def test_costs_and_distances_follow_current_stripe(self):
        for x in (8, 127, 128, 247):
            for stripe in (105, 127.5, 144.5):
                cols, start, base, off = agent.racing_column_geometry(x, stripe, 26, 6)
                self.assertEqual(cols, tuple(px for px in range(x-156, x+157, 6) if 8<=px<=248))
                self.assertEqual(cols[start], x)
                self.assertEqual(base,tuple(1.1*(abs(px-stripe)>7)+.014*abs(px-stripe) for px in cols))
                self.assertEqual(off,tuple(agent.racing_detour_ticks(x,px,stripe) for px in cols))

    def test_new_obstacle_on_identical_geometry_changes_the_route(self):
        lane=Image.new('L',(256,256))
        ImageDraw.Draw(lane).line((128,0,128,255),fill=255,width=3)
        empty=Image.new('L',lane.size)
        obs=SimpleNamespace(frame=100,info={'grid_frames':4},program=[])
        def plan(mask):
            return agent.track_course(lane,mask,empty,(128,220,1),obs)
        before=plan(empty)
        blocked=empty.copy()
        ImageDraw.Draw(blocked).rectangle((117,119,139,173),fill=255)
        after=plan(blocked)
        self.assertNotEqual(after,before)
        self.assertEqual(plan(empty),before)
        for cache in (agent.racing_column_geometry,agent.racing_row_geometry,route_layers):
            self.assertEqual(cache.cache_info().maxsize,128)
            cache.cache_clear()
        self.assertEqual(plan(blocked),after)
