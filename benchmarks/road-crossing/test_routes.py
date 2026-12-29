"""Check road bindings and camera decisions separately from the original traffic suite."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


HERE = Path(__file__).resolve().parent
ROUTES = (
    ("birch", "top", "ArrowUp", "pink"),
    ("dune", "right", "ArrowRight", "pink"),
    ("kite", "bottom", "s", "pink"),
    ("rush", "top", "ArrowUp", "lime"),
)


def brief(name):
    fields = json.loads((HERE / "games" / f"{name}.json").read_text())
    return fields["controls"], fields["description"]


class RouteWords(unittest.TestCase):
    arrows = ("Use the arrow keys. Tap Up to advance one lane, Down to retreat, "
              "and Left or Right to sidestep.")
    letters = ("Tap S toward the gate, W to step back, or A and D to go left and right. "
               "Each tap moves one space.")
    up = ("Guide the hot-pink walker from the bottom to the top curb. "
          "Each new lane lights a lamp. A hit sends you back.")
    down = ("Guide the cyan courier from the top curb to the gate below. "
            "A hit sends you back, but you keep a light for each new lane.")

    def test_practice_bindings(self):
        for name, _, key, color in ROUTES:
            with self.subTest(name=name):
                self.assertEqual(road_instructions(*brief(name)), (key, color))

    def test_other_crossings(self):
        left = "Tap Left Arrow to hop one lane, Right to go back, or Up and Down to move along a lane."
        west = "Get the yellow runner from the right to the left curb. Dodge trucks."
        for controls, goal, key, color in (
            (self.arrows, self.up, "ArrowUp", "pink"),
            (self.letters, self.down, "s", "cyan"),
            (left, west, "ArrowLeft", "yellow"),
        ):
            with self.subTest(goal=goal):
                self.assertEqual(road_instructions(controls, goal), (key, color))

    def test_reversed_pairs(self):
        for controls in (self.letters.replace("left and right", "right and left"),
                         self.letters.replace("A and D", "D and A")):
            with self.subTest(controls=controls):
                self.assertIsNone(road_instructions(controls, self.down))

    def test_later_remap(self):
        for controls, goal, remap in ((self.letters, self.down, " S moves up."),
                                      (self.arrows, self.up, " Up moves down.")):
            for fields in ((controls + remap, goal), (controls, goal + remap)):
                with self.subTest(fields=fields):
                    self.assertIsNone(road_instructions(*fields))

    def test_key_effects_without_destination(self):
        for controls in (self.arrows, self.letters):
            with self.subTest(controls=controls):
                self.assertIsNone(road_instructions(controls, "Guide the cyan courier past trucks."))

    def test_multiple_destinations(self):
        for controls, goal in (
            (self.letters, self.down.replace("gate below", "gate below or the left edge")),
            (self.arrows, self.up.replace("top curb", "top or bottom curb")),
        ):
            with self.subTest(goal=goal):
                self.assertIsNone(road_instructions(controls, goal))

    def test_implied_road_needs_progress_and_collision(self):
        goal = "Guide the hot-pink walker from the bottom to the top curb. "
        for fragment in ("Each new lane lights a lamp.", "A hit sends you back.",
                         "Each lamp shows the lane speed. A hit sends you back.",
                         "Each new row lights a lamp. A hit earns an extra point."):
            with self.subTest(fragment=fragment):
                self.assertIsNone(road_instructions(self.arrows, goal + fragment))

    def test_only_hazards_have_color(self):
        for hazard in ("hot pink trucks", "hot-pink cars"):
            with self.subTest(hazard=hazard):
                goal = f"Guide the walker from the bottom to the top curb. Avoid {hazard}."
                self.assertIsNone(road_instructions(self.arrows, goal))


class RouteCamera(unittest.TestCase):
    def play(self, name, side, color, **scene):
        obs = traffic.camera(side=side, color="hotpink" if color == "pink" else color, **scene)
        controls, goal = brief(name)
        obs.info.update(controls=controls, description=goal)
        return traffic.decision(Agent(), obs)

    def test_clear_landing(self):
        for name, side, key, color in ROUTES:
            with self.subTest(name=name):
                self.assertEqual(self.play(name, side, color), ("press_key", key))

    def test_ambiguous_player_or_stationary_lanes(self):
        for name, side, _, color in ROUTES:
            for scene in (dict(twin=True), dict(moving=False)):
                with self.subTest(name=name, scene=scene):
                    self.assertEqual(self.play(name, side, color, **scene), ("skip", None))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit), str(HERE)]
    from agent import Agent
    from moving_lanes import road_instructions
    import test_traffic as traffic
    from gga.protocol import Observation, tools, validate

    traffic.Observation, traffic.tools, traffic.validate = Observation, tools, validate
    result = unittest.main(argv=["routes"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 10 and not result.skipped
    if passed:
        pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
                for name in ("agent.py", "moving_lanes.py")}
        with args.output.open("x") as stream:
            print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
    sys.exit(0 if passed else 1)
