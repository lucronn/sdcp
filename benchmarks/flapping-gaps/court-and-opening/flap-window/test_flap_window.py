from types import SimpleNamespace
import unittest

from flap_flight import FlapArc, flap_delay


class FlapWindowTests(unittest.TestCase):
    def test_narrow_window_waits_one_frame_for_the_top_of_the_arc(self):
        # With these camera measurements a flap at frame four puts the apex
        # exactly on the upper rim; the next tick leaves room at both rims.
        args = (96., 3.5, .2, 4, 16, 68, 126)
        self.assertEqual(flap_delay(*args, None), 0)
        self.assertEqual(flap_delay(*args, 36), 1)

    def test_delayed_launch_reads_only_the_matching_camera_frame(self):
        arc = FlapArc()
        arc.begin(12, 18)
        obs = SimpleNamespace(last_action={"tool": "sequence", "ok": True},
                              frames=[(.85,b"a"),(.9,b"b"),(.95,b"c"),(1.,b"d")])
        scene = lambda y: (40., y, 16, 16, 240, [])
        def decode(jpeg):
            self.assertEqual(jpeg, b"b")
            return scene(115)
        arc.observe(obs,16,4,20,scene(109),decode)
        for frame,y in ((20,108),(24,94),(28,84),(32,79),(36,80),(40,84)):
            arc.observe(obs,frame,4,20,scene(y),decode)
        self.assertEqual(arc.rise,36)
        self.assertIsNone(arc.launch)

    def test_refused_input_and_missing_launch_picture_supply_no_rise(self):
        for ok in (False,True):
            with self.subTest(ok=ok):
                arc=FlapArc()
                arc.begin(12,18)
                obs=SimpleNamespace(last_action={"tool":"sequence","ok":ok},frames=[])
                scene=(40.,111,16,16,240,[])
                for frame in (16,20,24):
                    arc.observe(obs,frame,4,20,scene,lambda jpeg:self.fail("No matching picture"))
                self.assertIsNone(arc.rise)
                self.assertIsNone(arc.launch)
