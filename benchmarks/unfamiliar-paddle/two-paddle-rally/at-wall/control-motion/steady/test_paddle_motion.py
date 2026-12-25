import unittest
from types import SimpleNamespace

from paddle import PaddleMotion, Shape


def guards(left=50, right=50):
    return Shape(left, 20, 30, 5), Shape(right, 180, 30, 5)


class MotionTest(unittest.TestCase):
    keys = {"left": ("w", "s"), "right": ("ArrowUp", "ArrowDown")}

    def step(self, watcher, frame, middle, end, pulse=None, *, held=None, receipt=None, missing=False, size=(200, 200)):
        obs = SimpleNamespace(frame=frame, image=b"picture", info={"fps": 20, "grid_frames": 4},
                              frames=[(i/20, b"picture") for i in range(frame-3+missing, frame+1)],
                              last_action=receipt if receipt is not None else {"frame":frame,"ok":True,"tool":"hold_keys"},
                              held={"keys": [held] if held else []})
        return watcher.update(obs, size, middle, end, pulse, self.keys)

    def test_two_distinct_wrong_keys_and_restart(self):
        m = PaddleMotion()
        self.assertFalse(self.step(m, 8, guards(), guards(), (0,50,1,.15,4), held="s"))
        self.assertFalse(self.step(m,12,guards(50,54),guards(50,58),(0,50,1,.15,8),held="s"))
        self.assertFalse(self.step(m,16,guards(50,62),guards(50,65),(0,50,-1,.15,12),held="w"))
        self.assertTrue(self.step(m,20,guards(50,60),guards(50,56)))
        self.assertIsNone(m.contrary)

    def test_matching_cancels_contrary(self):
        m = PaddleMotion()
        self.step(m,8,guards(),guards(),(0,50,1,.15,4),held="s")
        self.step(m,12,guards(50,54),guards(50,58),(0,50,-1,.15,8),held="w")
        self.assertIsNotNone(m.contrary)
        self.assertFalse(self.step(m,16,guards(47,58),guards(44,58)))
        self.assertIsNone(m.contrary)

    def test_missing_stale_or_refused_evidence(self):
        for opts in (dict(missing=True), dict(held="w"), dict(receipt={"frame":4,"ok":True,"tool":"hold_keys"}),
                     dict(receipt={"frame":8,"ok":False,"tool":"hold_keys"}),
                     dict(receipt={"frame":8,"ok":True,"tool":"hold_keys","dropped":[1]})):
            m = PaddleMotion()
            opts = {"held":"s", **opts}
            self.step(m,8,guards(),guards(),(0,50,1,.15,4),**opts)
            self.step(m,12,guards(50,54),guards(50,58))
            self.assertIsNone(m.contrary)
        for frame,opts in [(12,{"size":(210,200)}),(16,{}),(12,{"missing":True})]:
            m = PaddleMotion()
            self.step(m,8,guards(),guards(),(0,50,1,.15,4),held="s")
            self.step(m,frame,guards(50,54),guards(50,58),**opts)
            self.assertIsNone(m.contrary)

    def test_ambiguous_motion_yields_no_side(self):
        for mid,end in ((guards(),guards()),(guards(53,54), guards(56,58)),
                        (guards(50,66),guards(50,58)),(guards(50,48),guards(50,46))):
            self.assertIsNone(PaddleMotion.moving_side(guards(),mid,end,1))

    def test_static_grid_connects_real_moves_only(self):
        def retained(**changes):
            m = PaddleMotion()
            self.step(m,8,guards(),guards(),(0,50,1,.15,4),held="s")
            self.step(m,12,guards(50,54),guards(50,58))
            packet = dict(frame=16,image=b"picture",info={"grid_frames":4,"fps":20},
                          frames=[(i/20,b"picture") for i in range(13,17)])
            m.unchanged(SimpleNamespace(**{**packet,**changes}))
            self.assertIsNone(m.window)
            return m.contrary
        self.assertEqual(retained(),("s",12))
        self.assertIsNone(retained(frame=20))
        self.assertIsNone(retained(image=b"new"))
        self.assertIsNone(retained(frames=[(i/20,b"picture") for i in (13,15,16)]))
        self.assertIsNone(retained(frames=[(i/20,b"new" if i==14 else b"picture") for i in range(13,17)]))
