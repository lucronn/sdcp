import unittest
from types import SimpleNamespace

from agent import confirmed_flight_keys, shield_approach_drift


class ShieldApproachTest(unittest.TestCase):
    def test_confirmed_held_keys_and_no_movement(self):
        obs = SimpleNamespace(frame=48, held={"keys":["a","w"]},
                              last_action={"tool":"sequence", "ok":True, "run_frame":45})
        self.assertEqual(confirmed_flight_keys(obs), ("a","w"))
        obs.held["keys"] = []
        self.assertEqual(confirmed_flight_keys(obs), ())

    def test_faults_and_ambiguous_or_stale_controls(self):
        for receipt, keys in (({"replaced":True},["d"]), ({"dropped":[1]},["d"]),
                              ({"run_frame":44},["d"]), ({"run_frame":49},["d"]),
                              ({"ok":False},["d"]), ({},["a","d"]), ({},["ArrowDown"])):
            obs = SimpleNamespace(frame=48, held={"keys":keys},
                                  last_action={"tool":"sequence","ok":True,"run_frame":45,**receipt})
            self.assertIsNone(confirmed_flight_keys(obs))

    def test_held_movement_changes_only_a_close_visible_approach(self):
        ship, drift = (80,27), (8,-2)
        self.assertEqual(shield_approach_drift(ship,None,drift,("a",)), drift)
        self.assertEqual(shield_approach_drift(ship,(0,27),drift,("a",)), drift)
        self.assertEqual(shield_approach_drift(ship,(79,28),drift,None), drift)
        actual = shield_approach_drift(ship,(79,28),drift,("a",))
        self.assertAlmostEqual(actual[0], -5.42)
        self.assertAlmostEqual(actual[1], -.52)
