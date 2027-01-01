from copy import deepcopy
import unittest

from gga import scoring

from clock_score_bounds import error, predict, score_interval


def episode(minutes, raw, *, played=180, direction="maximize", state="playing", normalized=None):
    spec = dict(reference=50 if direction == "minimize" else 100, direction=direction)
    score = scoring.normalize(raw, spec["reference"], direction) if raw is not None else normalized
    return dict(status="ok", state=state, raw=raw, normalized=score, reference=spec,
                render=dict(game_s=played, state_s={state: played}, best_by_minute=minutes))


class ScoreIntervalTests(unittest.TestCase):
    def test_cutoff_rounds_down_and_skips_current_bucket_for_upper_bound(self):
        row = episode([10, 30, 50], 50)
        cut = score_interval(row, 119.99, 20, scoring)
        self.assertEqual(cut["cutoff_s"], 119.95)
        self.assertEqual(cut["raw"], [10, 50])
        self.assertEqual(cut["normalized"], [0.1, 0.5])
        boundary = score_interval(row, 120, 20, scoring)
        self.assertEqual(boundary["raw"], [30, 50])

    def test_missing_values_are_one_sided(self):
        cut = score_interval(episode([None, 20, None], 50), 45, 20, scoring)
        self.assertEqual(cut["raw"], [None, 20])
        self.assertEqual(cut["normalized"], [0, 0.2])
        self.assertEqual(error(cut["raw"], 25)["distance"], 5)
        self.assertIsNone(error(cut["raw"], 25)["midpoint_absolute_error"])
        unknown = score_interval(episode([None, None, None], None, normalized=0), 90, 20, scoring)
        self.assertIsNone(unknown["raw"])
        self.assertEqual(unknown["normalized"], [0, 1])

    def test_menu_zero_ends_with_its_coverage(self):
        menu = episode([None], None, played=45, state="menu", normalized=0)
        cut = score_interval(menu, 35, 20, scoring)
        self.assertEqual(cut["normalized"], [0, 0])
        self.assertIsNone(cut["raw"])
        beyond = score_interval(menu, 50, 20, scoring)
        self.assertFalse(beyond["horizon_covered"])
        self.assertEqual(beyond["normalized"], [0, 1])

    def test_incomplete_and_exact_terminal_horizons_for_maximum(self):
        row = episode([10, 25], 30, played=60)
        terminal = score_interval(row, 60, 20, scoring)
        self.assertEqual(terminal["raw"], [30, 30])
        beyond = score_interval(row, 170, 20, scoring)
        self.assertEqual(beyond["evidence"], "incomplete_horizon")
        self.assertEqual(beyond["raw"], [30, None])
        self.assertEqual(beyond["normalized"], [0.3, 1])

    def test_minimizing_orders_raw_bounds_and_improves_normalized_score(self):
        row = episode([140, 100, 70], 70, direction="minimize")
        cut = score_interval(row, 119.99, 20, scoring)
        self.assertEqual(cut["raw"], [70, 140])
        self.assertEqual(cut["normalized"], [50 / 140, 50 / 70])
        beyond = score_interval(row, 240, 20, scoring)
        self.assertEqual(beyond["raw"], [None, 70])
        self.assertEqual(beyond["normalized"], [50 / 70, 1])

    def test_predict_reads_neither_target_timing_nor_score(self):
        local = dict(registration="reg", notebook="book", game_seconds=180, per_game=[
            episode([0, 0, 0], 0) | {"game": "a", "seed": 1}, episode([0, 0, 0], 0) | {"game": "b", "seed": 2}])
        registration = dict(games=["a", "b"], seeds={"a": 1, "b": 2}, clock_hz=20)
        clock = dict(notebook="book", full_kernel="owner/study/1", source={"full": "pin"}, predictions=[
            dict(game="a", seed=1, budget_s=180, fitted_on=["b"], actual_game_s=130,
                 predicted_game_s={"ubuntu_calibrated": 120, "same_title_kaggle_short": 121}),
            dict(game="b", seed=2, budget_s=180, fitted_on=["a"], actual_game_s=120,
                 predicted_game_s={"ubuntu_calibrated": 140, "same_title_kaggle_short": 110})])
        independent = deepcopy(clock)
        independent["clocks"] = {"full": {"a": {}, "b": {}}}
        independent["predictions"][0]["actual_game_s"] = 1000
        independent["predictions"][0]["predicted_game_s"]["same_title_kaggle_short"] = 0
        self.assertEqual(predict(clock, local, registration, "reg", scoring),
                         predict(independent, local, registration, "reg", scoring))


if __name__ == "__main__":
    unittest.main()
