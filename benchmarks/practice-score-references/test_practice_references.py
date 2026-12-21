import unittest
from unittest.mock import Mock

from practice_references import METRICS, circuit_reference, game_reference, saved_report


class PracticeReferenceTests(unittest.TestCase):
    def setUp(self):
        self.sdk = Mock()
        self.sdk.floor_of.return_value = 3
        self.sdk.normalize.return_value = .25
        self.sdk.aggregate.return_value = .5
        self.registry = {g: {'scoring': dict(metric=m, reference=88, direction='maximize', idle=3)}
                         for g, m in METRICS.items()}

    def receipt(self, game, **fields):
        row = dict(game=game, minutes=.5, game_s=30, steps=149, agent_errors=0, refused=0,
                   dropped=0, last_observation_s=29.8, raw_score=None, gateway_row={'score': 0.0},
                   decision_grid=dict(first_frame=4, grid_frames=4, last_frame=596,
                                      observed_points=149, unobserved_points=0))
        return dict(row, **fields)

    def reference(self, receipt):
        return game_reference(receipt, self.registry, self.sdk)

    def test_zero_and_an_absent_gateway_reading_keep_separate_provenance(self):
        receipt = self.receipt('off_line', racing={'best_visible': 0})
        row = self.reference(receipt)
        self.sdk.floor_of.assert_called_once_with(self.registry['off_line']['scoring'])
        self.sdk.normalize.assert_called_once_with(0, 88, 'maximize', 3)
        self.assertEqual(row['comparisons']['observed']['value'], 0)
        self.assertEqual((row['gateway_row'], row['raw_score']), ({'score': 0.0}, None))
        del receipt['racing']
        reading = self.reference(receipt)['comparisons']['observed']
        self.assertEqual((reading['normalized'], reading['unavailable']), (None, 'missing_observation'))
        self.sdk.normalize.assert_called_once()

    def test_unknown_or_incompatible_rule_keeps_measured_value(self):
        for adjustment in ({'metric': 'distance'}, {'direction': 'minimize'}, {'reference': True},
                           {'idle': float('inf')}, {'reference': 3}):
            rule = self.registry['off_line']['scoring']
            with self.subTest(adjustment=adjustment):
                registry = {'off_line': {'scoring': dict(rule, **adjustment)}}
                reading = game_reference(self.receipt('off_line', racing={'best_visible': 7}),
                                         registry, self.sdk)['comparisons']['observed']
                self.assertEqual((reading['value'], reading['normalized']), (7, None))
        external = self.reference(self.receipt('unfamiliar'))
        self.assertEqual(external['comparisons']['observed']['unavailable'], 'missing_or_incompatible_rule')

    def test_dollars_use_reconciled_card_and_keep_unknown_legs_unknown(self):
        legs = [dict(reliable=True, result_cash=60, confirmed_peak=50),
                dict(reliable=True, result_cash=None, confirmed_peak=20)]
        receipt = self.receipt('asteroid_capitalist', flight_earnings=dict(confirmed_dollars=80, legs=legs))
        row = self.reference(receipt)['comparisons']
        self.assertEqual([v['value'] for v in row.values()], [60, 80])
        legs[0]['reliable'] = False
        row = self.reference(receipt)['comparisons']
        self.assertTrue(row['highest_single_balance']['lower_bound'])
        self.assertEqual([v['value'] for v in row.values()], [20, None])
        del receipt['flight_earnings']['legs']
        self.assertEqual([v['value'] for v in self.reference(receipt)['comparisons'].values()], [None, 80])

    def test_complete_circuit_uses_lower_bound_and_rejects_the_missing_tail(self):
        episodes = [self.receipt('off_line', racing={'best_visible': 17}),
                    self.receipt('blarglike', displayed_peak=dict(floor=2, nutrients=3, battery=12, score=6)),
                    self.receipt('cavebots', cave_survival={'best_battle_hud_interval': {'duration_s': 29.8}}),
                    self.receipt('asteroid_capitalist', flight_earnings=dict(confirmed_dollars=12,
                                 legs=[dict(reliable=True, result_cash=12)]))]
        report = saved_report({'episodes': episodes}, self.registry, self.sdk)
        self.assertTrue(all(m['mean'] == .5 and m['lower_bound'] for m in report['means'].values()))
        self.sdk.normalize.assert_any_call(29, 88, 'maximize', 3)
        for alteration in ({'game_s': 25}, {'minutes': .6}, {'last_observation_s': 29.4},
                           {'decision_grid': {}}, {'refused': 1}):
            partial = self.reference(dict(episodes[0], **alteration))
            means = circuit_reference([partial, *report['games'][1:]], self.sdk)
            self.assertTrue(all(v['mean'] is None for v in means.values()))
        self.assertIsNone(circuit_reference(report['games'][:3], self.sdk)['sum_across_lives']['mean'])
        episodes[-1]['flight_earnings'].pop('legs')
        means = saved_report({'episodes': episodes}, self.registry, self.sdk)['means']
        self.assertEqual((means['highest_single_balance']['mean'], means['sum_across_lives']['mean']), (None, .5))
