"""Regression checks for the real opening records and counterfactual forecasts."""

import copy
import json
from pathlib import Path
import tempfile
import unittest

from measurements import measure, opening, read, summarize
from score import HERE, backtest, benchmarks_dir, estimate, ranked_runs, transfer_weight


class CalibrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = benchmarks_dir()
        cls.rules = read(cls.root / "practice-score-references/organizer.json")["scoring"]
        cls.history = read(HERE / "history.json")[:2]
        cls.anchors = ranked_runs(cls.root, cls.history, cls.rules)
        cls.sample = read(cls.root / "round-entry/monochrome/sample.json")

    def test_team_best_and_submission_scores(self):
        results = [(a["ref"], a["public_score"]) for a in self.anchors]
        self.assertEqual(results, [(60604440, .164), (60649316, .161)])
        report = estimate(self.sample, self.anchors, self.rules)
        self.assertEqual(report["estimate"], .1625)
        self.assertIsNone(report["opening_weight"])
        self.assertEqual(report["coverage"]["unobserved_public_games"], 12)
        self.assertAlmostEqual(report["forward_validation"]["mae"], .003)
        row = report["candidate"]["scenarios"]["sum_across_lives"]
        self.assertEqual(row["lower_bounds"], ["cavebots"])
        self.assertAlmostEqual(row["normalized"]["blarglike"], 8 / 901)
        self.assertAlmostEqual(row["weighted_observation"], .02342198418896686)

    def test_leakage_and_chronological_order(self):
        anchors = ranked_runs(self.root, self.history[::-1], self.rules)
        self.assertEqual(anchors, self.anchors)
        old = read(self.root / self.history[1]["sample"])
        report = estimate(old, anchors, self.rules)
        self.assertEqual(report["estimate"], .164)
        self.assertEqual(len(report["anchors"]), 1)
        self.assertIsNone(report["forward_validation"]["mae"])
        with self.assertRaisesRegex(ValueError, "no earlier"):
            estimate(opening(old, "installed"), anchors, self.rules)

    def test_duplicate_or_unmatched_releases(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            ranked_runs(self.root, self.history * 2, self.rules)
        bad = copy.deepcopy(self.history)
        bad[0]["side"] = "trial"
        with self.assertRaisesRegex(ValueError, "disagree"):
            ranked_runs(self.root, bad, self.rules)

    def test_missing_or_different_measurement(self):
        for key, bad in [("seed", 1), ("value", None), ("clean", False),
                         ("turns", 148), ("unit", "seconds")]:
            sample = copy.deepcopy(self.sample)
            sample["comparison"]["blarglike"]["trial"][key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError):
                estimate(sample, self.anchors, self.rules)
        with self.assertRaisesRegex(ValueError, "four"):
            summarize(opening(self.sample), {})

    def test_one_sixteenth_sensitivity_does_not_train_on_candidate(self):
        sample = copy.deepcopy(self.sample)
        sample["comparison"]["off_line"]["trial"]["value"] += 390.5
        report = estimate(sample, self.anchors, self.rules)
        self.assertEqual(report["estimate"], .1625)
        scenario = report["opening_sensitivity"]["if_opening_gains_persist"]
        self.assertAlmostEqual(scenario, .1625 + .5 / 16)

    def test_survival_is_an_integer_minimum_and_no_credit_for_better_minimum(self):
        sample = copy.deepcopy(self.sample)
        sample["comparison"]["cavebots"]["trial"]["value"] = 26.8
        report = estimate(sample, self.anchors, self.rules)
        normalized = report["candidate"]["scenarios"]["sum_across_lives"]["normalized"]
        self.assertAlmostEqual(normalized["cavebots"], 26 / 600)
        self.assertEqual(report["opening_sensitivity"]["if_opening_gains_persist"], .1625)
        pair = report["opening_sensitivity"]["comparisons"][0]["scenarios"]["sum_across_lives"]
        self.assertEqual(pair["proxy_only"], ["cavebots"])
        self.assertEqual(pair["eligible_change_over_16"], 0)

    def test_learn_only_from_earlier_predictions(self):
        anchors = copy.deepcopy(self.anchors)
        changed = anchors[1]["scenarios"]["sum_across_lives"]
        changed["normalized"]["off_line"] += .5
        anchors[1]["public_score"] = .164 + .25 / 16
        extra = copy.deepcopy(anchors[1])
        extra.update(ref=1, public_score=.9)
        checks = backtest(anchors + [extra])["checks"]
        self.assertIsNone(checks[0]["opening_weight"])
        self.assertAlmostEqual(checks[1]["opening_weight"], .5)
        self.assertAlmostEqual(checks[1]["predicted"], .164 + .25 / 16)
        self.assertEqual(transfer_weight(checks), 1)
        checks[0]["actual"] = 0
        self.assertEqual(transfer_weight(checks[:1]), 0)

    def test_unphysical_full_game_residual_stays_diagnostic(self):
        trial = opening(self.sample)
        trial["seconds"] = 600
        for row in trial["games"].values():
            row.update(value=10000, turns=2999)
        ranked = copy.deepcopy(trial)
        ranked["notebook"] = self.anchors[1]["notebook"]
        report = estimate(self.sample, self.anchors, self.rules, [ranked, trial])
        paired = report["full_game_check"]["paired"]["scenarios"]["sum_across_lives"]
        self.assertFalse(paired["compatible_with_split"])
        self.assertIsNone(paired["if_other_results_held"])
        self.assertEqual(report["estimate"], .1625)
        for key in ("practice_date", "practice_seed_salt"):
            with self.assertRaisesRegex(ValueError, "unmatched full game"):
                estimate(self.sample, self.anchors, self.rules,
                         [{**ranked, key: None}, {**trial, key: None}])
        trial["notebook"] = ranked["notebook"]
        with self.assertRaisesRegex(ValueError, "matching"):
            estimate(self.sample, self.anchors, self.rules, [ranked, trial])

    def test_compact_single_game_records(self):
        panel = opening(self.sample)
        with tempfile.TemporaryDirectory() as scratch:
            files = []
            for game, row in panel["games"].items():
                reading = dict(value=row["value"], normalized=self.anchors[0]["scenarios"]["sum_across_lives"]["normalized"][game],
                               evidence=row["evidence"], lower_bound=row["lower_bound"])
                choices = {"observed": reading}
                if game == "asteroid_capitalist":
                    choices = {"sum_across_lives": reading, "highest_single_balance": reading}
                episode = dict(game=game, steps=149, notebook_sha256=panel["notebook"], minutes=.5,
                               practice_date=panel["practice_date"], practice_seed_salt=panel["practice_seed_salt"],
                               game_s=30, seed=row["seed"], wall_capped_s=None, refused=0, dropped=0,
                               agent_errors=0, decision_grid=dict(first_frame=4, grid_frames=4,
                                                                 observed_points=149, unobserved_points=0),
                               practice_reference=dict(game=game, unit=row["unit"], comparisons=choices,
                                                       rule=self.rules[game], complete=True))
                path = Path(scratch) / (game + ".json")
                path.write_text(json.dumps(episode))
                files.append(path)
            compact = measure(files, self.rules)
            self.assertEqual(compact["notebook"], panel["notebook"])
            self.assertEqual(estimate(compact, self.anchors, self.rules)["estimate"], .1625)
            compact["practice_date"] = "2026-12-24"
            with self.assertRaisesRegex(ValueError, "practice_date"):
                estimate(compact, self.anchors, self.rules)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                measure(files + files[:1], self.rules)
            episode["dropped"] = 1
            path.write_text(json.dumps(episode))
            with self.assertRaisesRegex(ValueError, "incomplete"):
                measure(files, self.rules)
