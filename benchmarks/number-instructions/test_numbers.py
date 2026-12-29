"""Run against the extracted modules and organizer environment passed on the command line."""
from itertools import permutations
from pathlib import Path
import sys
import unittest


class NumberInstructions(unittest.TestCase):
    goal = "join tiles that show the same number."
    order = "slide the numbers in order from top left and leave the lower right corner empty."

    def test_split_sentences_and_arbitrary_bindings(self):
        for right, down, left, up in permutations("qvmb"):
            expected = (right, down, left, up)
            for text in (
                f"slide right with {right} or left with {left}. for vertical moves, "
                f"press {up} to go up or {down} to go down.",
                f"to slide, press {left} for left, {down} for down, {right} for right or {up} for up.",
                f"slide the tiles. {up} shifts up, {down} down, {left} left and {right} right.",
            ):
                self.assertEqual(agent.sliding_keys(text, self.goal), expected, text)

    def test_legend_and_rule_in_other_field(self):
        text = "move the tiles with d, f, g and r."
        rule = "r slides up, d right, g down and f left. " + self.goal
        self.assertEqual(agent.sliding_keys(text, rule), ("d", "g", "f", "r"))

    def test_ambiguous_or_missing_directions(self):
        for legend in (
            "press q for up, b for down or t for right.",
            "press q for up, q for down, t for right or n for left.",
            "press q for up, w for up, t for right or n for left.",
            "press q for up or down, b for down, t for right or n for left.",
            "press q for up, b for down, t for right or n for left. q moves down.",
            "press q for up, b for down, t for right or n for left. never press t.",
        ):
            self.assertFalse(agent.sliding_keys("slide the tiles, " + legend, self.goal), legend)

    def test_restricted_object_and_wrong_goal(self):
        keys = "press z for up, x for down, c for left or v for right."
        for prefix in ("slide the cursor, ", "move the player, ", "never slide the tiles, "):
            self.assertFalse(agent.sliding_keys(prefix + keys, self.goal))
        for rule in ("merge tiles with matching colors.", "join tiles of the same color to score a number."):
            self.assertFalse(agent.sliding_keys("slide the tiles, " + keys, rule))

    def test_order_across_fields(self):
        for controls, goal in (
            ("use arrow keys to put the tiles in ascending order from top left.",
             "slide the pieces until the gap is in the bottom right."),
            ("shift tiles with the arrows. leave the last square in the lower right vacant.",
             "arrange the numbers in sequence from the upper left."),
            ("tap a tile to slide it into the gap.", self.order),
        ):
            self.assertTrue(agent.ordered_rule(controls, goal), (controls, goal))

    def test_reject_other_gestures_and_end_conditions(self):
        for text in ("use arrows to move the cursor.", "click to highlight a tile.",
                     "do not click the tiles.", "tap a tile to select it."):
            self.assertFalse(agent.ordered_rule(text, self.order))
        for end in ("bottom left empty.", "bottom right occupied.", "bottom right colored."):
            self.assertFalse(agent.ordered_rule("slide tiles with arrow keys.",
                                                "put the numbers in order and leave the " + end))

    def test_single_slide_and_whole_line(self):
        instruction = "click a tile to slide it into the gap in its row or column."
        self.assertFalse(agent.ordered_line_controls(instruction))
        self.assertTrue(agent.ordered_line_controls(instruction + " all intervening tiles shift."))
        self.assertFalse(agent.ordered_line_controls(instruction + " only one tile can move."))


if __name__ == "__main__":
    root, kit = map(Path, sys.argv[1:])
    sys.path[:0] = [str(root.resolve()), str(kit.resolve())]
    import agent
    assert Path(agent.__file__).resolve().parent == root.resolve()
    unittest.main(argv=sys.argv[:1])
