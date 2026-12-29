"""Test positive and conflicting opening clauses on both GGA dispatch paths."""
from argparse import ArgumentParser
from pathlib import Path
import sys
import unittest


GOAL = "shoot red targets. avoid green targets."
SHOOT = "left click to shoot."
WALK = "use the arrow keys to walk one square per press."


class NamedCommands(unittest.TestCase):
    def test_same_command(self):
        for label in ("play", "start"):
            for clause in (
                f"click {label} to start",
                f"start by clicking {label}",
                f"to begin, click the {label} button",
                f"to start the game, tap on the ‘{label}’ button",
                f"launch the round by selecting the button marked {label}",
                f"left-click once on {label}",
                f"give {label} a click",
                f"begin a new game with one tap on {label}",
                f"to get going, click the button that reads {label}",
                f"use one left click on {label}",
                f"please click the {label} button with your left mouse button",
            ):
                with self.subTest(clause=clause):
                    opening = ("click", label)
                    text = clause + ". " + SHOOT
                    self.assertEqual(documented_start(text), opening)
                    self.assertIsNone(pointer_bindings(text, GOAL))
                    self.assertEqual(pointer_gameplay(text, GOAL, opening), SHOOT.rstrip("."))
                    self.assertEqual(BoardStart.from_controls(clause + ". " + WALK, "crates").label, label)

    def test_unsafe_clause(self):
        for clause in (
            "do not click play", "start by clicking play if the timer expires",
            "to begin, right-click the play button", "click play and hold",
            "click play or select start", "first, shift-click play", "click ‘play”",
            "tap play to restart", "double click the play button",
            "click play. press enter to start", "click play. tap start",
            "click play?", "click the button that says play twice",
            "only give play a click after the bell", "make two taps on play",
        ):
            with self.subTest(clause=clause):
                self.assertIsNone(BoardStart.from_controls(clause + ". " + WALK, "crates"))
                text = clause + ". " + SHOOT
                self.assertIsNone(pointer_bindings(text, GOAL))
                self.assertIsNone(pointer_gameplay(text, GOAL, documented_start(text)))

    def test_keyboard_and_icon(self):
        for text in ("space starts the round", "press space to begin", "start with space"):
            with self.subTest(text=text):
                self.assertEqual(BoardStart.from_controls(text + ". " + WALK, "crates").key, "Space")
        self.assertEqual(documented_start("click to start. " + SHOOT), ("click", None))
        self.assertIsNone(documented_start("play as black. click an empty square."))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("kit", type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(args.build.resolve() / "modules"), str(args.kit.resolve())]
    from agent import BoardStart, documented_start, pointer_bindings, pointer_gameplay

    unittest.main(argv=[sys.argv[0]], verbosity=2)
