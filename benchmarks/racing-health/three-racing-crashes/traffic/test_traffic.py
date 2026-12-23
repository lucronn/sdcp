"""Keep the obstacle count inside the committed car footprint and visible plan."""
import unittest
from agent import three_track_obstacles


class TrafficTests(unittest.TestCase):
    def setUp(self):
        self.car = (128,220,0)
        self.obstacles = [(124,158,136,169),(121,97,130,109),(133,64,147,80)]

    def test_three_visible_encounters(self):
        self.assertTrue(three_track_obstacles(self.obstacles,self.car,4,6))
        self.assertFalse(three_track_obstacles(self.obstacles[:2],self.car,4,6))

    def test_connected_shapes_are_one_encounter(self):
        close = [(124,158,136,169),(124,152,136,162),(121,97,130,109)]
        self.assertFalse(three_track_obstacles(close,self.car,4,6))

    def test_horizon_and_committed_column(self):
        near = self.obstacles[:2]
        self.assertFalse(three_track_obstacles(near+[(139,64,149,80)],self.car,4,6))
        self.assertFalse(three_track_obstacles(near+[(125,1,133,20)],self.car,4,6))
