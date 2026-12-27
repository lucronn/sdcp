"""Check a parity approach in an open room beside a wall off the exit path."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import agent


def room():
    cells = list('#' * 600)
    for row in range(3, 17):
        cells[row*30+7:row*30+24] = '.' * 17
    cells[315] = '@'
    cells[195] = 'f'
    cells[376] = '#'
    cells[381] = '>'
    return cells


def observation():
    info = dict(fps=20, grid_frames=4, width=1600, height=1000, remaining_s=30.)
    receipt = dict(ok=True, tool='skip', run_frame=37, received_frame=39, frame=40)
    return SimpleNamespace(frame=40, elapsed_s=2., last_action=receipt, info=info, image=b'frame')


def decide(cells, *, obs=None, retry=False, charge=15, prior=36, score=15):
    nav = agent.DungeonNavigator()
    nav.room_memory.frame = prior
    if retry:
        nav.trials[nav.setting] = 1
    hud = dict(floor=3, battery=charge, nutrients=5, score=score)
    with patch('agent.dungeon_scene', return_value=(cells, hud)):
        reply = nav.step(obs or observation())
    return reply.params.get('key'), nav


class OpenApproachTests(TestCase):
    def test_five_action_search_only_supports_the_exit_direction(self):
        cells = room()
        blocked = tuple(2 if tile == '>' else int(tile == '#') for tile in cells)
        _, catch = agent.flower_intercept_board(blocked)
        self.assertEqual(catch(285, 195, 5), 0)
        self.assertGreater(catch(345, 195, 5), 0)
        self.assertEqual(agent.bloom_parity_move(cells, 315, 381, 15, 4, True), 'ArrowUp')
        key, nav = decide(cells)
        self.assertEqual(key, 'ArrowDown')
        self.assertIsNone(nav.corridor)
        self.assertFalse(nav.reversals.recovering)

    def test_keep_an_approach_with_a_possible_catch(self):
        cells = room()
        cells[255] = '#'
        self.assertIsNone(agent.open_approach_exit(
            observation(), cells, 315, 381, 15, 'ArrowUp', 7, 'ArrowDown'))

    def test_keep_a_nearby_battery_and_immediate_pickups(self):
        for cell, tile in ((225, 'b'), (285, 'b'), (316, 'f')):
            cells = room()
            cells[cell] = tile
            self.assertIsNone(agent.open_approach_exit(
                observation(), cells, 315, 381, 15, 'ArrowUp', 7, 'ArrowDown'))

    def test_no_loss_or_neither_direction_supports_a_catch(self):
        cells = room()
        self.assertIsNone(agent.open_approach_exit(
            observation(), cells, 315, 381, 15, 'ArrowRight', 7, 'ArrowDown'))
        cells[376] = '.'
        self.assertIsNone(agent.open_approach_exit(
            observation(), cells, 315, 381, 15, 'ArrowUp', 7, 'ArrowDown'))

    def test_retry_low_reserve_gap_and_wrong_counter(self):
        for options in (dict(retry=True), dict(charge=11), dict(prior=32), dict(score=14)):
            with self.subTest(options=options):
                self.assertEqual(decide(room(), **options)[0], 'ArrowUp')

    def test_stale_observation_or_late_clock(self):
        for change in (dict(ok=False), dict(replaced=True), dict(frame=36), dict(run_frame=36)):
            obs = observation()
            obs.last_action.update(change)
            self.assertEqual(decide(room(), obs=obs)[0], 'ArrowUp')
        obs = observation()
        obs.info['remaining_s'] = 5.
        self.assertIsNone(agent.open_approach_exit(
            obs, room(), 315, 381, 15, 'ArrowUp', 7, 'ArrowDown'))
        # The existing deadline policy can still choose the stairs on its own.
        self.assertEqual(decide(room(), obs=obs)[0], 'ArrowDown')

    def test_unreadable_or_missing_board(self):
        cells = room()
        cells[100] = '?'
        self.assertIsNone(agent.open_approach_exit(
            observation(), cells, 315, 381, 15, 'ArrowUp', 7, 'ArrowDown'))
