"""Exercise the opening witness with the June first attempt and interrupted histories."""
import json
from pathlib import Path
from runpy import run_path
import tarfile
import unittest

HERE = Path(__file__).resolve().parent
PAIRS = run_path(str(HERE / "pairs.py"))
PAIR = run_path(str(PAIRS["SHARED"]["QUALIFICATION"] / "collect.py"))["first_floor_pair"]


class OpeningTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tarfile.open(HERE / "june-08-candidate.tar.xz") as archive:
            cls.witness = json.load(archive.extractfile("early-floor.json"))
            cls.turns = [row for row in map(json.loads, archive.extractfile("turns.jsonl")) if row["seconds"] <= 12]

    def find(self, turns, walls):
        return PAIR(turns, starting_frame=self.witness["full_charge_opening"]["frame"], starting_walls=walls)

    def test_first_pickup(self):
        with self.assertRaises(ValueError):
            PAIR(self.turns)
        pair = self.find(self.turns, self.witness["walls"])
        self.assertEqual(pair["frames"], self.witness["frames"])
        self.assertEqual(pair["images"], self.witness["images"])

    def test_other_walls(self):
        with self.assertRaises(ValueError):
            self.find(self.turns, "." * 600)

    def test_interrupted_first_floor(self):
        frame = self.witness["frames"][0] - 4
        with self.assertRaises(ValueError):
            self.find([r for r in self.turns if r["frame"] != frame], self.witness["walls"])
        for change in ({"key": "r"}, {"hud": {"floor": 2}}, {"hud": {"battery": 0}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                rows = [dict(r, **change) if r["frame"] == frame else r for r in self.turns]
                self.find(rows, self.witness["walls"])


if __name__ == "__main__":
    unittest.main()
