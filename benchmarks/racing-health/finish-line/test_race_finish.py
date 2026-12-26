import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

import agent


class RacingFinishTests(unittest.TestCase):
    def test_count_only_ticks_after_next_application(self):
        def ticks(seconds):
            return agent.racing_horizon({"remaining_s":seconds,"fps":20,"grid_frames":4})
        self.assertEqual([ticks(s) for s in (0, .2, .25, .4, 1.45, 1.5, 600)],
                         [0, 0, 1, 4, 25, 26, 26])
        self.assertEqual(ticks(None),26)
        self.assertEqual(ticks(float("nan")),26)
        self.assertEqual(agent.racing_horizon({"remaining_s":.2,"grid_frames":4}),26)

    def test_last_partial_grid_in_native_and_portable_search(self):
        lane = Image.new("L",(256,256))
        lane.paste(255,(124,0,132,256))
        blank = Image.new("L",lane.size)
        obs = SimpleNamespace(info={"remaining_s":.35,"fps":20,"grid_frames":4},held={"keys":[]},frame=4,program=[])
        args=(lane,blank,blank,(128,220,1.),obs)
        actual = agent.track_course(*args)
        self.assertEqual(list(actual),[0,0,0])
        with patch.object(agent,"footprint_route",return_value=None):
            self.assertEqual(agent.track_course(*args),actual)
            with patch.object(agent,"np",None):
                self.assertEqual(agent.track_course(*args),actual)
        obs.info["remaining_s"]=.2
        self.assertEqual(agent.track_course(*args),())

    def test_obstacle_beyond_finish_cannot_change_remaining_steering(self):
        lane=Image.new("L",(256,256))
        lane.paste(255,(124,0,132,256))
        clear=Image.new("L",lane.size)
        orange=clear.copy()
        orange.paste(255,(104,124,152,139))
        obs=SimpleNamespace(info={"remaining_s":.4,"fps":20,"grid_frames":4},frame=4,program=[],held={"keys":[]})
        self.assertEqual(agent.track_course(lane,orange,clear,(128,220,.6),obs),
                         agent.track_course(lane,clear,clear,(128,220,.6),obs))
