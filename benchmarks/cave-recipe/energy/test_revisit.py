"""Exercise the early visit against changed offers, missing readings and a new battle.
Run with PYTHONPATH set to the rebuilt candidate's extracted source directory.
"""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
from agent import CaveManager, CaveOrder


class RevisitTests(unittest.TestCase):
    point = (460, 252)

    def waiting(self):
        manager = CaveManager()
        manager.active = True
        manager.order = CaveOrder('inspect site', self.point, 1., frame=20, hover=self.point)
        with patch('agent.cave_tooltip', side_effect=['site', 'smelter']):
            self.assertIsNone(manager.reconcile(None, {}, 2., 2, 2, 10))
        self.assertIn(self.point, manager.low_energy_smelters)
        self.assertEqual(manager.sites[self.point], 8.)
        return manager

    def observe(self, manager, seconds, budget, *, pointer=None, tiles=None, labels=()):
        obs = SimpleNamespace(info={'width': 960, 'height': 540}, image=b'', elapsed_s=seconds,
                              frame=round(20 * seconds), held={'pointer': pointer}, last_action={})
        image = Image.new('RGB', (960, 540))
        with (patch('agent.cave_image', return_value=image),
              patch.object(manager, 'read_balances', return_value=budget),
              patch('agent.cave_tiles', return_value=tiles or {}),
              patch('agent.cave_tooltip', side_effect=labels)):
            return manager.decide(obs)

    def test_early_move_requires_a_current_budget_and_exposed_site(self):
        for budget in [(2, 2, 10), (3, 1, 10), (3, 2, 4), (None, 2, 10)]:
            with self.subTest(budget=budget):
                state = self.waiting()
                self.assertEqual(self.observe(state, 3., budget), ('skip', {}))
        state = self.waiting()
        action, _ = self.observe(state, 3., (3, 2, 10), tiles={self.point: 'stone'})
        self.assertNotEqual(action, 'move')
        state = self.waiting()
        self.assertEqual(self.observe(state, 3., (3, 2, 10)),
                         ('move', {'x': self.point[0], 'y': self.point[1]}))
        self.assertNotIn(self.point, state.low_energy_smelters)

    def test_obscured_menu_missing_pointer_and_changed_balance(self):
        for pointer, labels, budget in [(list(self.point), [None], (3, 2, 10)),
                                         ([0, 0], [], (3, 2, 10)),
                                         (list(self.point), ['site', 'smelter'], (2, 2, 10))]:
            with self.subTest(pointer=pointer, budget=budget):
                state = self.waiting()
                self.observe(state, 3., (3, 2, 10))
                action, _ = self.observe(state, 4., budget, pointer=pointer, labels=labels)
                self.assertNotEqual(action, 'press_key')

    def test_new_battle_discards_previously_seen_smelters(self):
        state = self.waiting()
        state.reset_battle()
        self.assertFalse(state.low_energy_smelters)


if __name__ == '__main__':
    unittest.main()
