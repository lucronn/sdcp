"""Edges around real orange overlap are required to replace the ordinary reading."""
import unittest
from types import SimpleNamespace
from PIL import Image
import agent


class ImpactCarTest(unittest.TestCase):
    def colors(self):
        car = Image.new('L',(256,256))
        fill = car.copy()
        orange = car.copy()
        car.paste(255,(120,212,136,228))
        fill.paste(255,(120,222,136,228))
        orange.paste(255,(124,214,131,227))
        car.paste(0,(124,214,131,227))
        fill.paste(0,(124,214,131,227))
        return SimpleNamespace(car=car, filled=fill, hazards=orange)

    def test_opposing_edges_recover_a_hidden_center(self):
        c=self.colors()
        self.assertEqual(agent.impact_car(c,(129,221),None),(128,220,5/13))

    def test_keep_an_existing_car_measurement(self):
        self.assertEqual(agent.impact_car(self.colors(),(129,221),(126,221,.37)),(126,221,.37))

    def test_incomplete_evidence_preserves_unknown(self):
        c=self.colors()
        self.assertIsNone(agent.impact_car(c,None,None))
        c.car.paste(0,(135,210,137,230))
        self.assertIsNone(agent.impact_car(c,(128,220),None))

    def test_no_orange_or_unrelated_position_preserves_reading(self):
        c=self.colors()
        ordinary=(130,220,.38)
        self.assertEqual(agent.impact_car(c,(155,220),ordinary),ordinary)
        c.hazards.paste(0,(0,0,256,256))
        self.assertEqual(agent.impact_car(c,(128,220),ordinary),ordinary)

    def test_last_full_car_does_not_acquire_a_new_low_fill(self):
        c=self.colors()
        self.assertIsNone(agent.impact_car(c,(128,220),None,previously_full=True))
        self.assertEqual(agent.impact_car(c,(128,220),None,previously_full=False),(128,220,5/13))

    def test_contact_during_the_next_available_program(self):
        hazard = Image.new('L', (256,256))
        obs = SimpleNamespace(frame=100, info={'grid_frames':2}, program=[])
        car = (40,80,.4)
        hazard.putpixel((40,80),255)
        self.assertFalse(agent.coasting_track_contact(hazard,car,obs,4))
        hazard.putpixel((40,68),255)
        self.assertTrue(agent.coasting_track_contact(hazard,car,obs,4))

    def test_future_keys_already_scheduled_can_clear_the_path(self):
        hazard = Image.new('L',(256,256))
        hazard.putpixel((33,68),255)
        car = (52,80,.4)
        obs = SimpleNamespace(frame=100,info={'grid_frames':2},program=[
            {'start_frame':100,'end_frame':102,'keys':['ArrowLeft']}])
        self.assertTrue(agent.coasting_track_contact(hazard,car,obs,4))
        obs.program.append({'start_frame':102,'end_frame':104,'keys':['ArrowRight']})
        self.assertFalse(agent.coasting_track_contact(hazard,car,obs,4))

    def test_each_tick_clamps_at_the_actual_road_edge(self):
        keys=[{'start_frame':4,'end_frame':5,'keys':['ArrowLeft','ArrowUp']},
              {'start_frame':5,'end_frame':6,'keys':['ArrowRight','ArrowDown']}]
        x,y=agent.track_position_at_tick(9,9,keys,4)
        self.assertEqual((x,y),(8,8))
        self.assertEqual(agent.track_position_at_tick(x,y,keys,5),(14,14))

    def test_missing_scroll_or_grid_cannot_authorize_a_recovery(self):
        hazard=Image.new('L',(256,256),255)
        for grid,speed in ((0,5),(9,5),(4,0),(4,float('nan'))):
            obs=SimpleNamespace(frame=40,info={'grid_frames':grid},program=[])
            self.assertFalse(agent.coasting_track_contact(hazard,(40,80,.5),obs,speed))
