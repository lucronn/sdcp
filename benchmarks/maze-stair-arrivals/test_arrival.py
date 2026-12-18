"""Verify that a missing intermediate picture or incorrect debit invalidates a crossing."""

import copy
import unittest
from check import HERE, action, packed, validate_window


class ArrivalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = packed(HERE / "march-trial.json.gz")
        import json

        traces = [
            json.loads(line)
            for line in (HERE / "march-stair.jsonl").read_bytes().splitlines()
        ]
        completed = next(t for t in traces if t["saw_middle"] and not t["active"])
        index = completed["origin"] // 4 - 1
        cls.rows = run["turns"][index : index + 4]
        cls.args = (
            action(cls.rows[0])[1],
            completed["arrow"],
            completed["middle"],
            completed["end"],
        )

    def test_original_two_steps(self):
        result = validate_window(self.rows, *self.args)
        self.assertEqual(result["duration_frames"], 12)

    def test_input_failures(self):
        for frame in range(1, 4):
            for change in (
                {"ok": False},
                {"dropped": ["key"]},
                {"notice": "reset"},
                {"error": "late"},
                {"replaced": True},
                {"received_frame": self.rows[frame]["frame"] + 1},
                {"run_frame": self.rows[frame]["frame"] - 4},
            ):
                with self.subTest(index=frame, change=change):
                    rows = copy.deepcopy(self.rows)
                    rows[frame]["previous"].update(change)
                    self.assertIsNone(validate_window(rows, *self.args))

    def test_wrong_room_or_charge(self):
        for index, field in (
            (2, "battery"),
            (3, "battery"),
            (3, "nutrients"),
            (3, "floor"),
        ):
            rows = copy.deepcopy(self.rows)
            rows[index]["hud"][field] += 1
            self.assertIsNone(validate_window(rows, *self.args))
        rows = copy.deepcopy(self.rows)
        rows[-1]["raw"] = rows[2]["raw"]
        rows[-1]["corrections"] = rows[2]["corrections"]
        self.assertIsNone(validate_window(rows, *self.args))

    def test_missing_picture_or_unrequested_arrow(self):
        self.assertIsNone(validate_window(self.rows[:2] + self.rows[3:], *self.args))
        rows = copy.deepcopy(self.rows)
        rows[1]["params"]["key"] = (
            "ArrowDown" if self.args[1] != "ArrowDown" else "ArrowUp"
        )
        self.assertIsNone(validate_window(rows, *self.args))


if __name__ == "__main__":
    unittest.main()
