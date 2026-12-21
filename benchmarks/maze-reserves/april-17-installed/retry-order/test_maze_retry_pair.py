import unittest

from agent import DungeonNavigator


class RetryPair(unittest.TestCase):
    def state(self):
        nav = DungeonNavigator()
        nav.start_board = (0, 3, (), bytes(4))
        nav.room_memory.reserves.targets[(2, '@..>')] = 7
        nav.use_charge_route = False
        nav.trials = {nav.SETTINGS[0]: 24}
        nav.charge_trials = {nav.OPENING: 31}
        nav.setting = nav.SETTINGS[1]
        nav.run_peak = 40
        return nav

    def test_pair_a_new_leader_then_resume_other_settings(self):
        nav = self.state()
        setting = nav.setting
        nav.choose_retry()
        self.assertEqual((nav.setting, nav.use_charge_route), (setting, True))
        self.assertEqual(nav.trials[setting], 40)
        nav.run_peak = 51
        nav.choose_retry()
        self.assertEqual(nav.charge_trials[setting], 51)
        self.assertEqual((nav.setting, nav.use_charge_route), (nav.SETTINGS[2], False))

    def test_no_pair_without_a_comparison_or_after_a_tie(self):
        for condition in ('no-reserve', 'first-plain', 'no-charged', 'charged-tie', 'plain-tie', 'already-paired'):
            with self.subTest(condition=condition):
                nav = self.state()
                if condition == 'no-reserve':
                    nav.room_memory.reserves.targets.clear()
                elif condition == 'first-plain':
                    nav.trials.clear()
                elif condition == 'no-charged':
                    nav.charge_trials.clear()
                elif condition == 'charged-tie':
                    nav.run_peak = 31
                elif condition == 'plain-tie':
                    nav.trials[nav.SETTINGS[0]] = 40
                else:
                    nav.charge_trials[nav.setting] = 30
                nav.choose_retry()
                self.assertFalse(nav.use_charge_route)
                self.assertEqual(nav.setting, nav.SETTINGS[0] if condition == 'first-plain' else nav.SETTINGS[2])

    def test_changed_opening_discards_scores_and_reserve(self):
        nav = self.state()
        nav.exhausted = True
        nav.observe_run(list('@b.>'), dict(floor=1, nutrients=1, score=1, battery=50), True)
        self.assertEqual((nav.setting, nav.use_charge_route), (nav.OPENING, True))
        self.assertEqual((nav.trials, nav.charge_trials, nav.room_memory.reserves.targets), ({}, {}, {}))
