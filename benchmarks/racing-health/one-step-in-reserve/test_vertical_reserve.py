from types import SimpleNamespace
import unittest

from PIL import Image

from agent import track_course


class VerticalReserveTests(unittest.TestCase):
    def setUp(self):
        self.line = Image.new("L", (256, 256))
        self.line.paste(255, (126, 0, 130, 256))
        self.orange = Image.new("L", self.line.size)
        self.blue = Image.new("L", self.line.size)
        self.obs = SimpleNamespace(frame=100, program=[], info={"grid_frames": 4})

    def plan(self, y=236, speed=43.5):
        return tuple(track_course(self.line, self.orange, self.blue, (128,y,.4), self.obs, speed))

    def test_keep_height_only_when_one_contact_tick_remains(self):
        self.assertEqual(self.plan(), (0, 0, 0, 0))
        for speed in (42, 52):
            self.assertEqual(self.plan(speed=speed), (4, 0, 0, 0))

    def test_rounding_at_reachable_row_boundary(self):
        self.assertEqual(self.plan(speed=42.9)[0], 4)
        self.assertEqual(self.plan(speed=43)[0], 0)
        self.assertEqual(self.plan(speed=51.4)[0], 0)
        self.assertEqual(self.plan(speed=51.5)[0], 4)

    def test_lower_row_available_to_escape_an_obstacle(self):
        # At tick five the projected center is row 20. Going down puts it at 26.
        self.orange.paste(255, (108, 9, 149, 17))
        self.assertEqual(self.plan(y=238)[0], 4)

    def test_timing_tracks_the_grid(self):
        self.obs.info["grid_frames"] = 3
        self.assertEqual(self.plan(speed=43.5), (4, 0, 0))
        self.assertEqual(self.plan(speed=55), (0, 0, 0))

    def test_committed_height_and_missing_evidence(self):
        self.obs.program = [dict(start_frame=100,end_frame=101,keys=["ArrowUp"])]
        self.assertEqual(self.plan(y=242), (0, 0, 0, 0))
        self.obs.info["grid_frames"] = 0
        self.assertEqual(self.plan(), ())
        self.obs.info["grid_frames"] = 4
        self.line.paste(0, (0,0,256,256))
        self.assertEqual(self.plan(), ())
