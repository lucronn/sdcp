"""Run with GGA_KIT pointing to the extracted Kaggle kit for SDK parity."""

import json
import math
import os
from pathlib import Path
import sys
import unittest

from splits import normalize, score_splits


def rows(split="public"):
    return [{"game_id": f"{split}-{i}", "split": split, "status": "skipped"}
            for i in range(16)]


class ScoreTests(unittest.TestCase):
    def test_floor_idle_and_direction(self):
        rule = {"floor": 1, "idle": 3, "reference": 9}
        self.assertEqual(normalize(6, rule), 0.5)
        self.assertEqual(normalize(2, rule), 0)
        self.assertEqual(normalize(3, {"reference": 9, "direction": "minimize"}), 1)
        self.assertEqual(normalize(18, {"reference": 9, "direction": "minimize"}), 0.5)
        self.assertEqual(normalize(0, {"reference": 9, "direction": "minimize"}), 0)

    def test_bad_rules_and_metrics(self):
        for rule in (None, {}, {"reference": 1, "floor": 1}, {"reference": True},
                     {"reference": 6, "idle": math.inf}, {"reference": 1, "direction": "up"}):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                normalize(1, rule)
        for value in (None, False, "12", math.nan, math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize(value, {"reference": 1})

    def test_two_splits_with_skips(self):
        data = rows() + rows("private")
        data[0].update(status="ok", value=1000, rule={"reference": 781})
        data[-1].update(status="ok", normalized_score=0.5)
        report = score_splits(data)
        self.assertEqual(report["public"]["score"], 0.0625)
        self.assertEqual(report["private"]["score"], 0.03125)
        self.assertEqual(report["public"]["games"]["public-0"], 1)

    def test_no_implicit_members_or_duplicate_ids(self):
        for data in ([], rows()[:-1], rows() + rows()[:1],
                     rows() + [{**rows()[0], "split": "private"}], rows() + rows("private")[:-1]):
            with self.subTest(count=len(data)), self.assertRaises(ValueError):
                score_splits(data)

    def test_invalid_or_mixed_readings(self):
        for reading in ({"normalized_score": math.nan}, {"normalized_score": -1},
                        {"normalized_score": 1.1}, {"status": "skipped", "value": 3},
                        {"value": 1, "rule": {"reference": 1}, "normalized_score": 1}):
            data = rows()
            data[0]["status"] = "ok"
            data[0].update(reading)
            with self.subTest(reading=reading), self.assertRaises(ValueError):
                score_splits(data)

    def test_gateway_skips_zeros_and_placeholders(self):
        results = [{"game_id": str(i), "score": None, "normalized_score": 0,
                    "status": "skipped: deadline"} for i in range(16)]
        data = {"per_game_results": results}
        membership = {str(i): "public" for i in range(16)}
        results[0].update(score=0.75, normalized_score=0.75, status="ok")
        results[1].update(score=0, status="ok")
        self.assertEqual(score_splits(data, membership)["public"]["score"], 0.75 / 16)
        with self.assertRaisesRegex(ValueError, "membership"):
            score_splits(data)
        with self.assertRaisesRegex(ValueError, "missing"):
            score_splits(data, {**membership, "extra": "private"})
        results[1]["score"] = None
        with self.assertRaisesRegex(ValueError, "placeholder"):
            score_splits(data, membership)
        results[1]["score"] = 0.3
        with self.assertRaisesRegex(ValueError, "disagrees"):
            score_splits(data, membership)

    @unittest.skipUnless(os.environ.get("GGA_KIT"), "set GGA_KIT for SDK parity")
    def test_organizer_parity(self):
        kit = Path(os.environ["GGA_KIT"]).resolve()
        sys.path.insert(0, str(kit))
        try:
            from gga import scoring
        finally:
            sys.path.pop(0)
        self.assertEqual(Path(scoring.__file__).resolve(), kit / "gga/scoring.py")
        games = json.loads((kit / "games.json").read_text())["games"]
        rules = [game["scoring"] for game in games.values()]
        rules.extend([{"reference": 22, "direction": "maximize", "floor": 2, "idle": 5},
                      {"reference": 13, "direction": "minimize"}])
        for rule in rules:
            ref = rule["reference"]
            for raw in (-2, 0, 1, 5, ref / 2, ref, ref * 2):
                expected = scoring.normalize(raw, ref, rule["direction"], scoring.floor_of(rule))
                self.assertEqual(normalize(raw, rule), expected)
        data = rows()
        for index, row in enumerate(data):
            row.update(status="ok", normalized_score=index / 15)
        expected = scoring.aggregate({row["game_id"]: row["normalized_score"] for row in data})
        self.assertEqual(score_splits(data)["public"]["score"], expected)
