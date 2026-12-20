"""Readings from a later game must belong to the same uninterrupted history."""
import json
import unittest

from recover import HERE, add_readings, inputs_for
from optical_patch import compact, make_patch, restore


class HistoricalReadings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, original, cls.old, cls.new, _ = inputs_for("july", HERE)
        cls.ledger = original["turns.jsonl"]
        cls.first = next(i for i, row in enumerate(cls.new) if row.get("maze_scene") and row["frame"] > 240)

    def up_to_first_gap(self):
        return [r.copy() for r in self.old[:self.first + 1]], [r.copy() for r in self.new[:self.first + 1]]

    def test_diverged_move_before_same_picture(self):
        old, new = self.up_to_first_gap()
        self.assertEqual([row[0] for row in add_readings(old, new)], [old[-1]["frame"]])
        old, new = self.up_to_first_gap()
        new[-2]["tool"] = "wait" if old[-2]["tool"] != "wait" else "press_key"
        self.assertEqual(add_readings(old, new), [])

    def test_missing_receipt_on_same_picture(self):
        old, new = self.up_to_first_gap()
        new[-1]["previous"] = dict(new[-1]["previous"], ok=False)
        self.assertEqual(add_readings(old, new), [])

    def test_edited_or_wrong_ledger_rejected(self):
        old, new = self.up_to_first_gap()
        encoded = make_patch(self.ledger, add_readings(old, new))
        self.assertEqual(restore(self.ledger, encoded)[self.first]["maze_scene"], new[-1]["maze_scene"])
        with self.assertRaisesRegex(ValueError, "different ledger"):
            restore(self.ledger + b"\n", encoded)
        modified = json.loads(encoded)
        modified["frames"][0]["hud"] = {"score": -1}
        with self.assertRaisesRegex(ValueError, "disagree"):
            restore(self.ledger, compact(modified))

    def test_absent_historical_counter_field(self):
        additions = add_readings(self.old, self.new)
        missing = next((f, scene) for f, _, scene in additions if "hud" not in self.old[f // 4 - 1])
        encoded = make_patch(self.ledger, additions)
        frame, actual = missing
        self.assertEqual(restore(self.ledger, encoded)[frame // 4 - 1]["maze_scene"], actual)


if __name__ == "__main__":
    unittest.main()
