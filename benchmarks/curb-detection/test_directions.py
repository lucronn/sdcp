"""Check the written evidence for an unambiguous road crossing."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


class Directions(unittest.TestCase):
    arrows = "Tap the arrow keys to move one square."
    letters = "Press D, S, W or A to hop your orange mouse right, down, up or left."
    route = "Cross from the western curb to the eastern curb. Dodge vans."

    def test_parallel_legend(self):
        for controls in (self.letters, self.letters.replace(", S, W or A", "/S/W/A"),
                         "Tap WASD to hop your orange mouse up, left, down and right."):
            with self.subTest(controls=controls):
                self.assertEqual(road_instructions(controls, self.route), ("d", "orange"))

    def test_order_and_coverage(self):
        for controls in (self.letters.replace("down, up", "up, down"),
                         self.letters.replace("W or A", "A or W"),
                         self.letters.replace("up or left", "up"),
                         self.letters.replace("D, S", "S, S"),
                         self.letters + " A moves you right.",
                         self.letters + " D moves the mouse west.",
                         self.letters + " W sends you to the bottom.",
                         self.letters + " Use D to head left."):
            with self.subTest(controls=controls):
                self.assertIsNone(road_instructions(controls, self.route))

    def test_legend_is_not_a_destination(self):
        for goal in ("Start at the top. Avoid traffic.", "Cross the road past trucks.",
                     "Dodge cars moving from the right to the left."):
            with self.subTest(goal=goal):
                self.assertIsNone(road_instructions(self.letters, goal))

    def test_named_destination(self):
        goal = ("Carry the cyan parcel from the lower edge of the road "
                "to checkpoint 42 at the upper edge. Dodge vans.")
        self.assertEqual(road_instructions(self.arrows, goal), ("ArrowUp", "cyan"))

    def test_separate_clauses(self):
        controls = "Tap A for left, S to hop down, D for right and W for up."
        route = "The purple glider starts on the north side. Board the tram at the south stop."
        rules = "Dodge trucks going left and right. A hit returns you to the north side."
        for fields in ((controls, route + " " + rules), (controls + " " + route, rules)):
            with self.subTest(fields=fields):
                self.assertEqual(road_instructions(*fields), ("s", "purple"))

    def test_source_and_goal_disagree(self):
        for goal in (self.route.replace("western", "eastern"),
                     self.route.replace("western", "upper"),
                     self.route + " Finish at the lower edge.",
                     self.route + " Start at the right."):
            with self.subTest(goal=goal):
                self.assertIsNone(road_instructions(self.letters, goal))

    def test_actor_and_moving_obstacles(self):
        goal = ("The green beetle is your player. Head north across the road. "
                "Stay clear of sliding red crates.")
        self.assertEqual(road_instructions(self.arrows, goal), ("ArrowUp", "green"))
        moving = goal.replace("Stay clear of sliding", "Avoid moving")
        self.assertEqual(road_instructions(self.arrows, moving), ("ArrowUp", "green"))
        self.assertIsNone(road_instructions(self.arrows, goal + " Avoid moving right."))
        for role in ("your opponent", "a rival", "a lamp"):
            self.assertIsNone(road_instructions(self.arrows, goal.replace("your player", role)))
        self.assertIsNone(road_instructions(self.arrows, goal.replace("Stay clear of", "Count")))

    def test_progress_and_collision_refer_to_the_player(self):
        goal = "Guide the blue owl to the left. Each new lane earns a red star. "
        for reset in ("A bump knocks you back to the nest.", "Getting hit sends you back."):
            self.assertEqual(road_instructions(self.arrows, goal + reset), ("ArrowLeft", "blue"))
        for reset in ("A bump knocks a star off.", "Getting hit resets your lights.",
                      "A collision returns the owl's score to zero."):
            self.assertIsNone(road_instructions(self.arrows, goal + reset))

    def test_multiple_possible_actors(self):
        for actor in ("your blue seal or the red bird", "the red fox and green hare"):
            self.assertIsNone(road_instructions(self.arrows, f"Guide {actor}. " + self.route))

    def test_unsupported_keys_and_conditions(self):
        for condition in ("The controls are randomized.", "Wait for the signal.",
                          "Moving right ends the game.", "Never head right.",
                          "D restarts the round.", "Press W to fire.", "Tap Q to go right.",
                          "Use an arrow key to move.", "D is disabled."):
            with self.subTest(condition=condition):
                self.assertIsNone(road_instructions(self.letters + " " + condition, self.route))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from moving_lanes import road_instructions

    result = unittest.main(argv=["directions"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 10 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "moving_lanes.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
