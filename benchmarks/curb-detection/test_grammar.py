"""Check named players, relative movement and progress on dry roads."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


class Grammar(unittest.TestCase):
    arrows = "Tap the arrow keys to hop one square."
    actor = "Guide Nori, the purple moth, from the west gate to the east gate."
    progress = "Each new furthest row earns a white star."
    reset = "An impact sends Nori home."
    table = "Tap once. W: up, A: back up, S: down, D: right."

    def test_player_in_either_field(self):
        for controls, goal, expected in (
            (self.arrows, self.actor + " Dodge trucks.", "ArrowRight"),
            ("Use arrows to move Lute, a bright purple moth.",
             "Tap Right to cross from the left curb to the right. Dodge trucks.", "ArrowRight"),
            (self.table, self.actor + " Dodge trucks.", "d"),
        ):
            with self.subTest(controls=controls):
                self.assertEqual(road_instructions(controls, goal), (expected, "purple"))

    def test_player_references(self):
        for player in ("Nori", "you", "the moth", "your moth"):
            goal = f"{self.actor} {self.progress} A crash takes {player} back."
            with self.subTest(player=player):
                self.assertEqual(road_instructions(self.arrows, goal), ("ArrowRight", "purple"))

    def test_other_references(self):
        for effect in ("sends Rue home", "sends the butterfly back", "resets Nori's points",
                       "returns your moth's score to zero", "sends Nori a bonus"):
            goal = f"{self.actor} {self.progress} A crash {effect}."
            with self.subTest(effect=effect):
                self.assertIsNone(road_instructions(self.arrows, goal))

    def test_other_players(self):
        for actor in ("Guide Nori, the purple moth, or Rue, the green fly,",
                      "Guide Nori, a purple moth, and Rue, a purple moth,",
                      "Guide a moth. Avoid Rue, a green fly,",
                      "Guide Nori, the purple truck,"):
            with self.subTest(actor=actor):
                goal = actor + " from left to right. Avoid traffic."
                self.assertIsNone(road_instructions(self.arrows, goal))

    def test_progress_language(self):
        for direction, progress in (
            ("Up", "Every new highest row lights a lamp."),
            ("Left", "Each new leftmost lane gives you a point."),
            ("Down", "Each new row down earns a star."),
            ("Right", "Whenever you enter a new lane, you earn one point."),
            ("Left", "Score a point each time you cross a new lane."),
        ):
            with self.subTest(progress=progress):
                goal = f"Take the blue ant {direction.lower()} across the road. {progress} A crash sends you to base."
                self.assertEqual(road_instructions(self.arrows, goal), ("Arrow" + direction, "blue"))

    def test_non_progress(self):
        for rule in ("Each new furthest lane costs a star.",
                     "Lose a point for every new row.", "Every lamp lights a new row.",
                     "Each new prize earns a lamp.", "The highest row has a lamp."):
            with self.subTest(rule=rule):
                goal = f"{self.actor} {rule} {self.reset}"
                self.assertIsNone(road_instructions(self.arrows, goal))

    def test_relative_key_in_each_direction(self):
        for key, heading, reverse in (("w", "up", "S"), ("a", "left", "D"),
                                      ("s", "down", "W"), ("d", "right", "A")):
            table = "Tap once. W: up, A: left, S: down, D: right."
            effects = {"W": "up", "A": "left", "S": "down", "D": "right"}
            control = table.replace(f"{reverse}: {effects[reverse]}", f"{reverse}: back up")
            goal = f"Move the pink snail {heading} across traffic."
            with self.subTest(heading=heading):
                self.assertEqual(road_instructions(control, goal), (key, "pink"))
                wrong = table.replace(f"{key.upper()}: {heading}", f"{key.upper()}: back up")
                self.assertIsNone(road_instructions(wrong, goal))

    def test_relative_effects(self):
        goal = f"{self.actor} {self.progress} {self.reset}"
        arrows = "Tap arrows. Left backs up, Right advances, and Up or Down moves along a lane."
        self.assertEqual(road_instructions(arrows, goal), ("ArrowRight", "purple"))
        for control in (arrows.replace("Left backs", "Right backs"),
                        arrows.replace("Up or Down", "Left or Down"),
                        self.table.replace("S: down, ", ""),
                        self.table.replace("back up", "advance"),
                        self.table + " D goes backward.",
                        self.arrows + " Tap Up to cross."):
            with self.subTest(control=control):
                self.assertIsNone(road_instructions(control, goal))

    def test_effects_need_a_destination(self):
        for control in (self.table, "Tap W to hop up, S to back up, A for left and D for right."):
            with self.subTest(control=control):
                self.assertIsNone(road_instructions(control, "Guide the purple moth. Avoid cars."))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from moving_lanes import road_instructions

    result = unittest.main(argv=["grammar"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 9 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "moving_lanes.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
