import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image, ImageDraw
import agent


class FullHealthTest(unittest.TestCase):
    def test_needs_two_adjacent_detections(self):
        meter = agent.RaceScroll()
        def read(frame, health, grid=4):
            return meter.confirm_full_health(None if health is None else (128, 200, health), frame, grid)
        self.assertFalse(read(4, 1))
        self.assertTrue(read(8, .98))
        self.assertFalse(read(12, .97))
        self.assertFalse(read(16, 1))
        self.assertFalse(read(24, 1))
        self.assertFalse(read(28, 1, 2))
        self.assertTrue(read(30, 1, 2))
        self.assertFalse(read(32, None, 2))
        self.assertFalse(read(34, 1, 2))
        meter.reset()
        self.assertFalse(read(36, 1, 2))
        self.assertFalse(read(38, float('nan'), 2))
        self.assertFalse(read(40, 1.01, 2))

    def test_normal_planner_and_fallback_receive_the_same_confirmed_reading(self):
        board = Image.new('RGB',(256,256),(255,222,173))
        drawer = ImageDraw.Draw(board)
        drawer.line((128,0,128,255),fill=(92,184,57),width=3)
        drawer.rectangle((120,208,135,223),fill=(29,144,252))
        obs = SimpleNamespace(image=b'', info={'grid_frames':4}, program=[], frame=4)
        meter = agent.RaceScroll()
        with patch.object(agent,'track_image',return_value=board) as decode, \
             patch.object(agent,'track_course',return_value=()) as main, \
             patch.object(agent,'track_route',return_value=(0,0,0,0)) as fallback:
            agent.race_action(obs,meter)
            self.assertEqual((main.call_args.kwargs['hit_cost'],fallback.call_args.kwargs['hit_cost']),(15,14))
            obs.frame=8
            agent.race_action(obs,meter)
            self.assertEqual((main.call_args.kwargs['hit_cost'],fallback.call_args.kwargs['hit_cost']),(.75,.75))
            decode.return_value=None
            obs.frame=12
            agent.race_action(obs,meter)
            decode.return_value=board
            agent.race_action(obs,meter)
            self.assertEqual(main.call_args.kwargs['hit_cost'],15)


if __name__=='__main__':
    unittest.main()
