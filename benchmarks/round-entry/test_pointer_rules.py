"""Check directional drops and target exclusions using the notebook's action readers."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


HOLD = "hold the left mouse button to drag and release it to drop."
KEEP = "keep the left mouse button down as you drag the ball, then let go to drop it."
MOVE = "move the red ball onto the blue square by dragging it."
GRAB = "grab the red ball and drag it over so it lands on the blue square."
FIRE = "use the left mouse button to fire."
SHOT = "after that, left-click to take a shot."
AVOID = "shoot the moving red targets while avoiding the green ones."
LEAVE = "go for the red targets as they move around. leave the green ones alone."


def parse(controls, goal):
    # The baseline consumes the original gameplay clauses without this step.
    if hasattr(agent, "pointer_phrases"):
        return agent.pointer_phrases(controls, goal)
    return controls, goal


class PointerRules(unittest.TestCase):
    def test_drop_method_after_destination(self):
        self.assertEqual(requested_pair(*parse(HOLD, MOVE), agent.COLOR_NAME), ("red", "blue"))

    def test_drop_with_anaphora(self):
        self.assertEqual(requested_pair(*parse(KEEP, GRAB), agent.COLOR_NAME), ("red", "blue"))

    def test_excluded_color_with_avoid(self):
        self.assert_target(FIRE, AVOID, "red", "green")

    def test_excluded_color_with_leave(self):
        self.assert_target(SHOT, LEAVE, "red", "green")

    def assert_target(self, controls, goal, color, excluded):
        pair = parse(controls, goal)
        self.assertEqual(requested_color(*pair, agent.COLOR_NAME), color)
        intent = target_intent(*pair, agent.COLOR_NAME)
        self.assertEqual(intent.excluded, (excluded,))
        self.assertTrue(intent.moving)

    def test_other_objects_and_reversed_roles(self):
        for text, colors in (
            ("pull the purple disc into the yellow box by dragging it.", ("purple", "yellow")),
            ("move the blue square onto the red ball by dragging it.", ("blue", "red")),
            ("take a yellow token and drag it onto a purple tile.", ("yellow", "purple")),
        ):
            with self.subTest(text=text):
                self.assertEqual(requested_pair(*parse(HOLD, text), agent.COLOR_NAME), colors)
        self.assert_target("left click to shoot.", "hit the flying green dots. avoid the red ones.",
                           "green", "red")

    def test_reject_altered_drops(self):
        for controls, goal in (
            (KEEP.replace("ball", "square"), GRAB),
            (HOLD.replace("left", "right"), MOVE),
            ("never " + HOLD, MOVE),
            (HOLD, "don't " + GRAB),
            (HOLD, MOVE.replace("onto", "from")),
            (HOLD, MOVE.replace("blue", "red")),
            (HOLD, GRAB.replace("red", "red or orange")),
            (HOLD, GRAB + " reverse the order."),
            (HOLD, MOVE + " instead move the blue square onto the red ball."),
        ):
            with self.subTest(controls=controls, goal=goal):
                self.assertEqual(parse(controls, goal), (controls, goal))
                self.assertIsNone(requested_pair(controls, goal, agent.COLOR_NAME))

    def test_reject_altered_shots(self):
        for controls, goal in (
            (SHOT.replace("left", "right"), LEAVE),
            ("only if ready, " + FIRE, AVOID),
            ("never " + FIRE, LEAVE),
            (FIRE, "do not " + AVOID),
            (SHOT, LEAVE.replace("green", "red")),
            (FIRE, AVOID.replace("red", "red or purple")),
            (FIRE, LEAVE + " shoot green targets instead."),
            (SHOT, LEAVE.replace("targets", "targets or dots")),
        ):
            with self.subTest(controls=controls, goal=goal):
                self.assertEqual(parse(controls, goal), (controls, goal))
                self.assertIsNone(requested_color(controls, goal, agent.COLOR_NAME))

    def test_keep_existing_bindings(self):
        for pair in ((HOLD, "drag a blue star to a green square."),
                     ("left click to shoot.", "hit red targets. avoid green targets.")):
            self.assertEqual(parse(*pair), pair)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from directed import requested_pair
    from targeting import requested_color, target_intent

    result = unittest.main(argv=["pointer"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
