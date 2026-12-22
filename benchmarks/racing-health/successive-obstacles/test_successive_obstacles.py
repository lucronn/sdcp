import unittest
from types import SimpleNamespace

from agent import successive_track_obstacles


class SuccessiveObstaclesTests(unittest.TestCase):
    def crossings(self, boxes, keys=(), cadence=4):
        obs = SimpleNamespace(frame=100, info={'grid_frames':cadence},
                              program=[{'start_frame':100,'end_frame':104,'keys':list(keys)}])
        return successive_track_obstacles(boxes,(128,220,1),obs,6)

    def test_separated_obstacles_on_both_edges_of_the_car(self):
        self.assertTrue(self.crossings([(113,128,123,136),(135,172,147,182)]))

    def test_fragments_of_one_encounter_are_not_two_hazards(self):
        self.assertFalse(self.crossings([(121,140,130,149),(128,146,138,157),(120,169,132,179)]))

    def test_outside_the_column_or_time_window(self):
        first=(121,92,132,104)
        for second in [(139,140,151,152),(121,1,132,12),(121,210,132,220)]:
            with self.subTest(second=second):
                self.assertFalse(self.crossings([first,second]))

    def test_queued_motion_changes_the_examined_column(self):
        boxes=[(143,110,159,122),(148,162,164,174)]
        self.assertFalse(self.crossings(boxes))
        self.assertTrue(self.crossings(boxes,['ArrowRight']))
        self.assertFalse(self.crossings(boxes,['ArrowRight'],cadence=0))
