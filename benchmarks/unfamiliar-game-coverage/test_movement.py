"""Regression cases for keyboard legends. Run with the release modules on PYTHONPATH."""

from itertools import permutations
import unittest

from movement import table_directions


def legend(verb, keys="hjkl", reverse=False):
    rows = [("Key", "Action"), ("---", "---")]
    rows.extend((key, f"{verb} {direction}") for key, direction in
                zip(keys, ("left", "down", "up", "right"), strict=True))
    return "\n".join("| " + " | ".join(row[::-1] if reverse else row) + " |" for row in rows)


class MovementTables(unittest.TestCase):
    def test_every_assignment_and_column_order(self):
        for keys in permutations("hjkl"):
            expected = (keys[3], keys[1], keys[0], keys[2])
            for reverse in (False, True):
                for verb in ("Slide", "Walk"):
                    text = legend(verb, keys, reverse)
                    with self.subTest(controls=text):
                        self.assertEqual(table_directions(text, tiles=verb == "Slide"), expected)

    def test_control_scope(self):
        self.assertEqual(table_directions(legend("Turn"), steering=True), ("l", "j", "h", "k"))
        self.assertEqual(table_directions(legend("Walk"), tiles=True), ())
        self.assertEqual(table_directions(legend("Slide")), ())
        for verb in ("Move camera", "Move the cursor", "Pan", "Select menu item", "Never walk"):
            self.assertEqual(table_directions(legend(verb)), ())

    def test_mixed_devices_and_names(self):
        table = """Device | Action | Input
Keyboard | Slide tiles down | ArrowDown
Keyboard | Slide tiles left | Left Arrow
Touch | Slide tiles left | swipe
Keyboard | Slide tiles up | Arrow Up
Keyboard | Slide tiles right | ArrowRight
Keyboard | Pause | P"""
        self.assertEqual(table_directions(table, tiles=True),
                         ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp"))
        self.assertEqual(table_directions(table.replace("Keyboard", "Mouse"), tiles=True), ())
        self.assertEqual(table_directions(table.replace("Pause | P", "Pause | ArrowRight"), tiles=True), ())

    def test_incomplete_or_conflicting_table(self):
        valid = legend("Walk")
        for text in (
            legend("Walk", "hjjl"),
            valid.replace("left", "up"),
            valid.replace("h |", "h or a |"),
            valid.rsplit("\n", 1)[0],
            valid + "\n| x | Walk up |",
            valid + "\n| j | Restart |",
            valid + "\nPress L to walk left.",
            "Do not use H.\n" + valid,
            "Use WASD to move.\n" + valid,
            valid + "\n" + valid,
        ):
            with self.subTest(controls=text):
                self.assertEqual(table_directions(text), ())
        self.assertEqual(table_directions(valid), ("l", "j", "h", "k"))
        self.assertEqual(table_directions(legend("Walk", "6789")), ("9", "7", "6", "8"))

    def test_legacy_briefs(self):
        for text in ("Move with WASD.", "Walk using H (left), J (down), K (up), L (right).",
                     "Use a | b to interact.", "Action | Key\nClimb (hold) | Space"):
            self.assertIsNone(table_directions(text))


if __name__ == "__main__":
    unittest.main()
