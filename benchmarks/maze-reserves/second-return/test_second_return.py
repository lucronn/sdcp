"""A paid return should change a choice only when another trip spends the exit reserve."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import agent


def board():
    cells = list('#' * 600)
    cells[306:314] = '...@...>'
    return cells


def observation():
    info = dict(fps=20, grid_frames=4, width=1600, height=1000, remaining_s=30.)
    receipt = dict(ok=True, tool='skip', run_frame=37, received_frame=39, frame=40)
    return SimpleNamespace(frame=40, elapsed_s=2., last_action=receipt, info=info, image=b'frame')


def history(charge):
    walk = agent.DungeonReversals()
    for player, cost in ((309, 2), (308, 1), (309, 0)):
        walk.observe(3, 313, 5, charge + cost, player)
    return walk


class SecondReturnTests(TestCase):
    def choice(self, charge=9, cells=None, obs=None, walk=None, key='ArrowLeft'):
        walk = walk or history(charge)
        return walk.protect_exit(obs or observation(), cells or board(), 309, 313, charge, key)

    def test_price_the_extra_round_trip(self):
        for charge in (8, 9):
            walk = history(charge)
            self.assertEqual(self.choice(charge, walk=walk), 'ArrowRight')
            self.assertTrue(walk.recovering)
            self.assertIsNone(self.choice(charge, walk=walk))
            self.assertEqual(walk.route(board(), 309, 313, charge), 'ArrowRight')

    def test_no_change_if_both_routes_have_four_or_neither_does(self):
        for charge in (6, 7, 10, 11):
            self.assertIsNone(self.choice(charge))

    def test_preserve_useful_moves(self):
        self.assertIsNone(self.choice(key='ArrowRight'))
        for position, tile in ((308, 'f'), (310, 'b'), (311, 'f'), (308, 'b')):
            cells = board()
            cells[position] = tile
            self.assertIsNone(self.choice(cells=cells))

    def test_interrupted_history(self):
        for floor, food, charge in ((3, 5, 7), (3, 6, 8), (4, 5, 8)):
            walk = history(9)
            walk.observe(floor, 313, food, charge, 308)
            walk.observe(floor, 313, food, charge-1, 309)
            self.assertIsNone(self.choice(charge-1, walk=walk))

    def test_ambiguous_image_or_bad_receipt(self):
        cells = board()
        cells[306] = '?'
        self.assertIsNone(self.choice(cells=cells))
        for change in (dict(ok=False), dict(replaced=True), dict(run_frame=36), dict(frame=36)):
            obs = observation()
            obs.last_action.update(change)
            self.assertIsNone(self.choice(obs=obs))
        obs = observation()
        obs.info['remaining_s'] = 5
        self.assertIsNone(self.choice(obs=obs))

    def navigate(self, *, retry=False, frame=36, score=15):
        nav = agent.DungeonNavigator()
        nav.reversals = history(9)
        nav.room_memory.frame = frame
        if retry:
            nav.trials[nav.setting] = 1
        hud = dict(floor=3, battery=9, nutrients=5, score=score)
        with patch('agent.dungeon_scene', return_value=(board(), hud)), \
                patch.object(nav.chase, 'decide', return_value='ArrowLeft'):
            reply = nav.step(observation())
        return reply.params.get('key'), nav.corridor

    def test_change_one_order_only(self):
        self.assertEqual(self.navigate(), ('ArrowRight', None))

    def test_preserve_retries_gaps_and_inconsistent_counters(self):
        for options in (dict(retry=True), dict(frame=32), dict(score=14)):
            self.assertEqual(self.navigate(**options)[0], 'ArrowLeft')
