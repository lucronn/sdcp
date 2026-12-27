"""Check the battery approach with a separate flower branch and a long exit."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import agent


def board():
    cells = list('#' * 600)
    cells[308:324] = '@......b.......>'
    for i in (278, 248, 218):
        cells[i] = '.'
    cells[184:189] = 'f...b'
    return cells


def observation():
    info = dict(fps=20, grid_frames=4, width=1600, height=1000, remaining_s=30.)
    receipt = dict(ok=True, tool='skip', run_frame=37, received_frame=39, frame=40)
    return SimpleNamespace(frame=40, elapsed_s=2., last_action=receipt, info=info, image=b'frame')


def decide(cells, charge=15, *, obs=None, nav=None, score=15):
    nav = nav or agent.DungeonNavigator()
    hud = dict(floor=3, battery=charge, nutrients=5, score=score)
    with patch('agent.dungeon_scene', return_value=(cells, hud)):
        reply = nav.step(obs or observation())
    return reply.params.get('key', reply.tool)


class StationApproachTests(TestCase):
    def test_charge_is_priced_before_a_catch(self):
        cells = board()
        walls = bytes(c == '#' for c in cells)
        direct = agent.dungeon_charge_plan(walls, (188, 315), 308, 323, 15)
        self.assertEqual(direct[:2], (6, 'ArrowRight'))
        self.assertEqual(agent.dungeon_charge_plan(walls, (315,), 188, 323, 17)[0], 4)
        self.assertEqual(decide(cells), 'ArrowUp')

    def test_shortfall_and_high_reserve_keep_the_original_route(self):
        for charge in (12, 13, 14, 16, 24):
            with self.subTest(charge=charge):
                self.assertEqual(decide(board(), charge), 'ArrowRight')

    def test_nearby_pickups_take_precedence(self):
        cells = board()
        cells[309] = 'f'
        self.assertEqual(decide(cells), 'ArrowRight')
        cells[309] = 'b'
        cells[315] = '.'
        self.assertEqual(decide(cells), 'ArrowRight')

    def test_flower_distance_uses_the_walls(self):
        cells = board()
        cells[185] = '#'
        self.assertEqual(decide(cells), 'ArrowRight')
        cells[185] = '.'
        cells[184], cells[183] = '.', 'f'
        self.assertEqual(decide(cells), 'ArrowRight')

    def test_each_step_needs_a_current_receipt(self):
        for change in (dict(dropped=True), dict(received_frame=41), dict(frame=36),
                       dict(run_frame=36), dict(tool='unknown'), dict(ok=False)):
            obs = observation()
            obs.last_action.update(change)
            self.assertEqual(decide(board(), obs=obs), 'ArrowRight')

    def test_partial_pictures_counters_and_clock(self):
        cells = board()
        cells[188 - 30] = '?'
        self.assertEqual(decide(cells), 'ArrowRight')
        self.assertEqual(decide(board(), score=14), 'ArrowRight')
        for update in (dict(width=800), dict(remaining_s=5), dict(grid_frames=3)):
            obs = observation()
            obs.info.update(update)
            self.assertEqual(decide(board(), obs=obs), 'ArrowRight')

    def test_retries_keep_the_existing_route(self):
        for name in ('trials', 'charge_trials'):
            nav = agent.DungeonNavigator()
            getattr(nav, name)[nav.setting] = 12
            self.assertEqual(decide(board(), nav=nav), 'ArrowRight')

    def test_two_approaches_with_opposite_keys_keep_the_exit(self):
        cells = board()
        for i in (338, 368, 398):
            cells[i] = '.'
        cells[424:429] = 'f...b'
        self.assertEqual(decide(cells), 'ArrowRight')

    def test_no_second_key_on_the_same_picture(self):
        nav = agent.DungeonNavigator()
        self.assertEqual(decide(board(), nav=nav), 'ArrowUp')
        self.assertIsNone(nav.corridor)
        obs = observation()
        obs.frame, obs.elapsed_s = 44, 2.2
        obs.last_action.update(tool='press_key', frame=44, run_frame=42, received_frame=43)
        self.assertEqual(decide(board(), nav=nav, obs=obs), 'skip')
