"""Check documented movement, destinations and implied crossing hazards."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


class InstructionRoles(unittest.TestCase):
    names = "Press Right to step, Up and Down to dodge, and Left to retreat."
    letters = "Tap S to jump down, W to step up, A for left and D for right."
    trip = "Guide the red runner from the left to the beacon on the right."
    road = trip + " Avoid trucks."

    def test_documented_pairs(self):
        games = Path(__file__).resolve().parent / "games"
        for name, key, color in (("birch", "ArrowLeft", "orange"), ("dune", "w", "lime"),
                                 ("kite", "ArrowDown", "orange"), ("rush", "d", "lime")):
            with self.subTest(name=name):
                fields = json.loads((games / f"{name}.json").read_bytes())
                actual = road_instructions(fields["controls"], fields["description"])
                self.assertEqual(actual, (key, color))

    def test_named_keys(self):
        self.assertEqual(road_instructions(self.names, self.road), ("ArrowRight", "red"))
        reordered = "Tap Up or Down to dodge, Left to retreat and Right to hop."
        self.assertEqual(road_instructions(reordered, self.road), ("ArrowRight", "red"))
        controls = "Tap Left, Right, Down or Up to hop."
        goal = "Guide the cyan pawn from the bottom to the top curb across traffic."
        self.assertEqual(road_instructions(controls, goal), ("ArrowUp", "cyan"))

    def test_goal_independent_of_legend(self):
        goal = "Take the blue courier from the top to the arch at the bottom. Avoid cars."
        self.assertEqual(road_instructions(self.letters, goal), ("s", "blue"))
        self.assertEqual(road_instructions(self.letters, self.road), ("d", "red"))

    def test_progress_and_reset(self):
        for rules in ("Every new safe row gives you a point. An impact takes you back.",
                      "Your first visit to any row adds a point. On impact, you start over.",
                      "A light for every lane you enter for the first time. A crash resets you.",
                      "Each row crossed for the first time earns a lamp. A collision returns you to base."):
            with self.subTest(rules=rules):
                self.assertEqual(road_instructions(self.names, self.trip + " " + rules), ("ArrowRight", "red"))

    def test_no_destination(self):
        for controls in (self.letters, "Tap WASD to step. Press D to go right.", self.names):
            self.assertIsNone(road_instructions(controls, "Guide the red runner through traffic."))

    def test_competing_destinations(self):
        goal = self.road + " Reach the bottom edge."
        for controls in (self.names, self.letters):
            self.assertIsNone(road_instructions(controls, goal))

    def test_incomplete_or_mixed_keys(self):
        for controls in ("Tap Right to hop, Up or Down to dodge.", "Press Right, Left or Up to move.",
                         self.letters.replace("A for left and ", ""), self.names + " Tap WASD to hop.",
                         self.letters + " Press Right to hop.",
                         self.names.replace("to step", "to shoot")):
            with self.subTest(controls=controls):
                self.assertIsNone(road_instructions(controls, self.road))

    def test_conflicting_effects(self):
        for controls in (self.names.replace("Up and Down", "Up and Right"),
                         self.names.replace("to dodge", "to go down and up"),
                         self.names.replace("to retreat", "to advance"),
                         self.letters.replace("step up", "step down"),
                         self.letters.replace("jump down", "jump down or up"),
                         self.letters + " D moves left."):
            with self.subTest(controls=controls):
                self.assertIsNone(road_instructions(controls, self.road))

    def test_unavailable_keys(self):
        for extra in ("Right is disabled.", "Right has no effect.", "Never tap Right.", "Up is unmapped."):
            self.assertIsNone(road_instructions(self.names, self.road + " " + extra))
        self.assertIsNone(road_instructions(self.letters + " D is unavailable.", self.road))

    def test_unrelated_lights_or_impacts(self):
        for rules in ("Each new safe lane earns a point.", "A crash resets you.",
                      "Each new row costs a point. A collision sends you back.",
                      "Each new safe row earns a lamp. A hit resets your score.",
                      "Each row you visit for the first time lights a lamp. A hit earns a point."):
            with self.subTest(rules=rules):
                self.assertIsNone(road_instructions(self.names, self.trip + " " + rules))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from moving_lanes import road_instructions

    result = unittest.main(argv=["roles"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 10 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "moving_lanes.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
