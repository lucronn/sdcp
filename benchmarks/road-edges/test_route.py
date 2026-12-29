"""Verify that named progress follows the declared route and still requires a gain and a reset."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


class Route(unittest.TestCase):
    controls = "Tap the arrows to hop. A hit sends you back to the nest."
    route = "Guide the blue beetle from the west nest to the east garden."

    def test_all_headings(self):
        for start, end, key in (("top", "bottom", "s"), ("west", "east", "d"),
                                ("right", "left", "a"), ("south", "north", "w")):
            with self.subTest(end=end):
                goal = (f"Take the purple ant from the {start} mound to the {end} logpile. "
                        "Each new row toward the logpile earns a light.")
                controls = "Tap WASD to hop. A collision returns you to the mound."
                self.assertEqual(road_instructions(controls, goal), (key, "purple"))

    def test_qualified_progress(self):
        for rule in ("Each new row towards the eastern garden gives you a star.",
                     "Every new lane closer to the garden lights a white lamp.",
                     "Whenever you enter a new lane toward the garden, you get a point."):
            with self.subTest(rule=rule):
                self.assertEqual(road_instructions(self.controls, f"{self.route} {rule}"), ("ArrowRight", "blue"))

    def test_wrong_destination(self):
        for place in ("nest", "tree", "western garden", "garden or the tower"):
            with self.subTest(place=place):
                goal = f"{self.route} Each new row toward the {place} earns a star."
                self.assertIsNone(road_instructions(self.controls, goal))

    def test_unspecified_heading(self):
        goal = "Guide the blue beetle to the garden. Each new lane toward the garden earns a point."
        self.assertIsNone(road_instructions(self.controls, goal))

    def test_missing_gain(self):
        for effect in ("costs a lamp", "never earns a point", "contains a light"):
            with self.subTest(effect=effect):
                goal = f"{self.route} Every new lane toward the garden {effect}."
                self.assertIsNone(road_instructions(self.controls, goal))

    def test_requires_a_reset(self):
        goal = f"{self.route} Each new row toward the garden earns a star."
        controls = "Tap the arrows to hop. A hit resets your stars."
        self.assertIsNone(road_instructions(controls, goal))

    def test_conflicting_keys(self):
        goal = f"{self.route} Each new lane toward the garden earns a lamp."
        self.assertIsNone(road_instructions(self.controls + " Left moves you right.", goal))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from moving_lanes import road_instructions

    result = unittest.main(argv=["route"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 7 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "moving_lanes.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
