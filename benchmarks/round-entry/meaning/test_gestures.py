"""Check directional and moving-target commands after launch extraction."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


DRAG = "hold the left mouse button on the red ball, drag it to the blue square and release it there"
DROP = "deliver as many red balls as you can. drop each ball on the blue square to score and get another delivery"
CLICK = "left-click a red target for a hit. green targets and empty water count as misses"
HIT = "hit as many moving red targets as possible and let the green ones pass"


class Gestures(unittest.TestCase):
    def drop(self, controls, goal, expected=("red", "blue")):
        self.assertEqual(requested_pair(*pointer_phrases(controls, goal), COLOR_NAME), expected)

    def shot(self, controls, goal, expected=("red", "green")):
        target = target_intent(*pointer_phrases(controls, goal), COLOR_NAME)
        self.assertIsNotNone(target)
        self.assertEqual((target.color, target.excluded, target.moving), (expected[0], (expected[1],), True))

    def test_repeated_mentions(self):
        self.drop(DRAG, DROP)
        self.shot(CLICK, HIT)

    def test_partial_delivery_roles(self):
        self.drop("hold the left mouse button on the ball, drag it onto the square and let go",
                  "make as many deliveries as you can by moving the red ball to the blue square")
        self.drop("pick up the ball with the left mouse button and keep it down as you slide across. release over the square to score",
                  "each red ball belongs on the blue square")
        self.drop("use the primary mouse button to drag and drop the ball",
                  "score a point every time you drop the red ball on the blue square")
        self.drop("left-click and hold the ball, move it onto the target, then let go of the button",
                  "deliver the red ball to the blue square again and again")

    def test_color_roles_across_fields(self):
        self.shot("use the left mouse button to take a shot. let green targets go by",
                  "see how many moving red targets you can hit")
        self.shot("then left-click each target you want to hit",
                  "pick off the red targets as they move across the screen and leave the green ones alone")
        self.shot("follow the moving targets with your mouse. left-click red ones for points and avoid green ones", "")
        self.shot("shoot with a left click", "each moving red target you hit earns a point. keep your fire off the green targets")

    def test_unfamiliar_roles(self):
        self.drop("grab the blue token with the primary button, slide it into the bin then release",
                  "put each token in the orange bin", ("blue", "orange"))
        self.drop("use the left button to drag and drop the square",
                  "bring the purple square to the yellow disc", ("purple", "yellow"))
        self.shot("spare orange stars. click each blue star for points",
                  "tag all flying blue stars", ("blue", "orange"))
        self.shot("fire with the left mouse button. ignore yellow dots",
                  "pick off the bouncing purple dots", ("purple", "yellow"))

    def test_conflicts_and_restrictions(self):
        static = "left-click red targets. spare moving green targets", ""
        self.assertEqual(pointer_phrases(*static), static)
        for goal in (DROP.replace("ball", "disc"), DROP.replace("blue", "purple"),
                     DROP.replace("red", "green"), "drop the blue square on the red ball",
                     "never " + DROP, DROP + ". wait until the light changes"):
            self.assertEqual(pointer_phrases(DRAG, goal), (DRAG, goal))
        for goal in (HIT.replace("red", "blue"), HIT.replace("green", "red"),
                     HIT.replace("targets", "stars"), "do not " + HIT,
                     HIT + ". hit the green targets", HIT + ". only if the light is on"):
            self.assertEqual(pointer_phrases(CLICK, goal), (CLICK, goal))
        for controls, goal in ((DRAG, DROP), (CLICK, HIT)):
            for other in ("never " + controls, controls.replace("left", "right"), "if ready, " + controls):
                self.assertEqual(pointer_phrases(other, goal), (other, goal))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from agent import COLOR_NAME, pointer_phrases
    from directed import requested_pair
    from targeting import target_intent

    result = unittest.main(argv=["gestures"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 5 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
