"""Reject timings whose control or observed scene work differs between released agents."""
import unittest
from unittest.mock import patch

import opening_cost as study
import filter_control


class ComparableInputs(unittest.TestCase):
    def reject_changed(self, mutate):
        evidence = study.HERE / "mac-pairs.json.gz"
        pairs = study.load(evidence)
        mutate(pairs["pairs"][0]["candidate"]["july"])
        original = study.load
        with patch.object(study, "load", side_effect=lambda path: pairs if path == evidence else original(path)):
            with self.assertRaises(AssertionError):
                study.replay_report("mac")

    def test_changed_arrow(self):
        def change(rows):
            row = next(r for r in rows if r["frame"] == 64)
            row["params"] = {"key": "ArrowUp"}
        self.reject_changed(change)

    def test_different_picture_with_same_action(self):
        def change(rows):
            row = next(r for r in rows if r["frame"] == 12)
            row["image_sha256"] = "0" * 64
        self.reject_changed(change)

    def test_skipped_scene_in_one_release(self):
        def change(rows):
            row = next(r for r in rows if r["frame"] == 12)
            row["scene_measured"] = not row["scene_measured"]
        self.reject_changed(change)

    def test_two_matching_but_incorrect_boards(self):
        evidence = study.HERE / "mac-filter.json.gz"
        data = study.load(evidence)
        for trace in data["boards"].values():
            first = next(row["boards"][0] for row in trace["july"] if row["boards"])
            first["rgb"] = "0" * 64
        original = study.load
        with patch.object(study, "load", side_effect=lambda path: data if path == evidence else original(path)):
            with self.assertRaises(AssertionError):
                filter_control.report("mac")


if __name__ == "__main__":
    unittest.main()
