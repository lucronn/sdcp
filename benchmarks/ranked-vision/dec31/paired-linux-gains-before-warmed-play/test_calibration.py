from copy import deepcopy
from fractions import Fraction
import unittest

from calibration import compare, evaluate, fitted_weight


def board(game, seed, candidate, hosted=None, model="controlled_http"):
    row = dict(game=game, seed=seed, seconds=30, linux_model=model,
               linux=dict(parent="1/4", candidate=candidate))
    if hosted is not None:
        row["kaggle"] = dict(parent="1/4", candidate=hosted)
    return row


class GainCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.panel = dict(training=[board("a", 1, "3/4", "3/4"), board("b", 2, "3/4", "1/4")],
                          cold_stress=[board("c", 3, "3/4", "0", "cold")], targets=[board("d", 4, "1")])

    def test_all_seeds_from_a_held_title_stay_together(self):
        rows = self.panel["training"]
        repeated = rows + [dict(rows[0], seed=9)]
        self.assertEqual(fitted_weight(rows), Fraction(1, 2))
        self.assertEqual(fitted_weight(repeated), fitted_weight(rows))
        self.assertEqual(compare(rows)["title_balanced_mae"], compare(repeated)["title_balanced_mae"])
        for fold in compare(repeated)["folds"]:
            self.assertNotIn(fold["game"], fold["other_titles"])

    def test_cold_controls_do_not_fit_a_warmed_gain(self):
        result = evaluate(self.panel)
        self.panel["cold_stress"][0]["kaggle"]["candidate"] = "1"
        changed = evaluate(self.panel)
        self.assertEqual(result["forecasts"], changed["forecasts"])
        self.assertNotEqual(result["cold_stress"], changed["cold_stress"])
        self.assertEqual(result["forecasts"][0]["historical_error_range"], ["1/4", "1"])

    def test_reject_mixed_conditions_reused_boards_and_target_leakage(self):
        for key, replacement in (
            ("training", [*self.panel["training"], self.panel["training"][0]]),
            ("training", [dict(self.panel["training"][0], linux_model="cold"), self.panel["training"][1]]),
            ("targets", [board("a", 5, "1")]),
            ("targets", [board("d", 4, "1", "1/2")]),
            ("targets", [board("d", 4, "2")]),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                panel = deepcopy(self.panel)
                panel[key] = replacement
                evaluate(panel)

    def test_flat_linux_observations_predict_zero_and_reveal_missed_gain(self):
        rows = [board("a", 1, "1/4", "1"), board("b", 2, "1/4", "1/4")]
        result = compare(rows)
        self.assertEqual(result["selected"], "linux")
        self.assertEqual(result["historical_max_absolute_error"], "3/4")


if __name__ == "__main__":
    unittest.main()
