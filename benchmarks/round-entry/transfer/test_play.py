"""Resolve post-start commands and verify the resulting actions from visible game objects."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


DRAG = ("Hold the left mouse button on the yellow disc, drag it to the purple box "
        "and release it there. Repeat for the next drop.")
DELIVER = ("Deliver as many yellow discs as you can. Every drop lights a dot. "
           "The disc and its destination move to new positions after each drop.")
AIM = "Left-click the flying blue stars to hit them."
SHOOT = ("Land a hit on each moving blue target. Avoid orange targets or the blue stars "
         "will disappear for three seconds. Score eight hits before time runs out.")
PLACE = "Click an empty square to place a black disc."
CAPTURE = ("You have the black discs. The opponent has white. Trap white discs between black "
           "discs to capture them. End with the most discs.")


def drop(controls, goal):
    return requested_pair(*pointer_phrases(controls.lower(), goal.lower()), COLOR_NAME)


def shot(controls, goal):
    return target_intent(*pointer_phrases(controls.lower(), goal.lower()), COLOR_NAME)


def gesture(controls, goal, draw_game):
    controls, goal = pointer_phrases(controls.lower(), goal.lower())
    frames = []
    for frame in range(9, 13):
        arena = Image.new("RGB", (480, 320), "#303030")
        draw_game(ImageDraw.Draw(arena), frame)
        buffer = BytesIO()
        arena.save(buffer, "JPEG", quality=93)
        frames.append((frame / 20, buffer.getvalue()))
    info = dict(controls=controls, description=goal, width=480, height=320, fps=20, grid_frames=4)
    obs = Observation(frame=12, elapsed_s=.6, frames=frames, image=frames[-1][1], info=info)
    return UnfamiliarGame().decide(obs)


class Gameplay(unittest.TestCase):
    def test_named_source_and_destination(self):
        self.assertEqual(drop(DRAG, DELIVER), ("yellow", "purple"))
        for source, target in (("green ball", "red square"), ("orange block", "blue ring")):
            controls = f"Hold the left button on the {source} and drag it into the {target}, then release."
            self.assertEqual(drop(controls, f"Move as many {source}s as possible."),
                             (source.split()[0], target.split()[0]))

    def test_reject_uncertain_drops(self):
        for other in (DELIVER.replace("yellow", "pink"), DELIVER.replace("discs", "rings"),
                      "Never " + DELIVER, DELIVER + " Wait until the bell."):
            self.assertIsNone(drop(DRAG, other))
        for controls in (DRAG.replace("left", "right"), DRAG.replace("purple", "yellow"),
                         DRAG.replace("to the", "near the"), DRAG + " Then swap the colors."):
            self.assertIsNone(drop(controls, DELIVER))

    def test_finds_drop_in_picture(self):
        def scene(draw, frame):
            draw.circle((134, 231), 23, "#ffdd00")
            draw.rectangle((310, 44, 364, 98), "#9e18e3")
        tool, action = gesture(DRAG, DELIVER, scene)
        self.assertEqual(tool, "drag")
        for key, value in zip(("x", "y", "x2", "y2"), (134, 231, 337, 71)):
            self.assertAlmostEqual(action[key], value, delta=3)

    def test_target_and_exclusion(self):
        for controls, goal in ((AIM, SHOOT), ("Click the moving blue dots.", "Hit all moving blue dots. Ignore orange dots.")):
            intent = shot(controls, goal)
            self.assertIsNotNone(intent)
            self.assertEqual((intent.color, intent.excluded, intent.moving), ("blue", ("orange",), True))

    def test_reject_target_conflicts(self):
        for other in (SHOOT.replace("blue", "red", 1), SHOOT.replace("orange", "blue"),
                      SHOOT.replace("stars", "gems"), SHOOT.replace("targets", "balls"),
                      SHOOT + " Hit red targets too.", SHOOT + " Wait for the bell."):
            self.assertIsNone(shot(AIM, other))
        for controls in ("Never " + AIM, AIM.replace("Left", "Right"), AIM.replace("blue", "green")):
            self.assertIsNone(shot(controls, SHOOT))

    def test_hits_moving_object(self):
        def scene(draw, frame):
            draw.circle((78 + 6 * frame, 139), 19, "#204de0")
            draw.circle((320 - 5 * frame, 106), 19, "#ff9000")
        tool, action = gesture(AIM, SHOOT, scene)
        self.assertEqual(tool, "click")
        self.assertAlmostEqual(action["y"], 139, delta=4)
        self.assertGreater(action["x"], 150)
        self.assertLess(action["x"], 201)

    def test_disc_side_ownership(self):
        self.assertEqual(disc_side(PLACE, CAPTURE), "black")
        self.assertIsNone(disc_side(PLACE, CAPTURE.replace("has white", "has black")))
        self.assertIsNone(disc_side(PLACE.replace("black", "white"), CAPTURE))
        self.assertIsNone(disc_side(PLACE, CAPTURE.replace("most", "fewest")))

    def test_chromatic_backdrop(self):
        pic = Image.new("RGB", (432, 292), "#402a64")
        draw = ImageDraw.Draw(pic)
        for y in range(8):
            for x in range(8):
                left, top = 84 + x * 32, 18 + y * 32
                draw.rectangle((left, top, left + 30, top + 30), "#c08b35")
                if x in (3, 4) and y in (3, 4):
                    draw.circle((left + 16, top + 16), 11, "black" if x != y else "white")
        reading = read_board(pic)
        self.assertIsNotNone(reading)
        self.assertEqual(reading[0], (OTHER_DIAGONAL, DIAGONAL))
        draw.rectangle((84, 18, 121, 55), "#402a64")
        self.assertIsNone(read_board(pic))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from agent import COLOR_NAME, UnfamiliarGame, pointer_phrases
    from directed import requested_pair
    from disc_board import DIAGONAL, OTHER_DIAGONAL, disc_side, read_board
    from gga.protocol import Observation
    from targeting import target_intent

    result = unittest.main(argv=["gameplay"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py", "disc_board.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
