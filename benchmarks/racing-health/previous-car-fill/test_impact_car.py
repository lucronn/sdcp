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
