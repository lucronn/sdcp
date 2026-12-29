"""Resolve a spatial drag endpoint and verify the handoff from a visible start cue."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


DRAG = ("hold the left mouse button on the red ball and drag it until its center "
        "is inside the blue square. release the button to deliver")
GOAL = ("deliver as many red balls as you can to the blue square. "
        "each successful drop moves both pieces to fresh locations")


def pair(controls, goal):
    return requested_pair(*pointer_phrases(controls, goal), COLOR_NAME)


def picture(waiting):
    image = Image.new("RGB", (480, 320), "#fff6df")
    draw = ImageDraw.Draw(image)
    if waiting:
        draw.rectangle((40, 60, 440, 260), "#283e44")
        draw.text((240, 200), "Space to begin", anchor="mm", fill="white",
                  font=ImageFont.load_default(size=24))
        draw.circle((170, 120), 17, "#ef3028")
        draw.rectangle((295, 103, 329, 137), "#1255e5")
    else:
        draw.circle((306, 190), 22, "#ef3028")
        draw.rectangle((92, 72, 160, 140), "#1255e5")
    buf = BytesIO()
    image.save(buf, "JPEG", quality=93)
    return buf.getvalue()


class DirectedDrops(unittest.TestCase):
    def test_both_objects_repeated(self):
        self.assertEqual(pair(DRAG, GOAL), ("red", "blue"))

    def test_other_shapes_and_reversed_direction(self):
        self.assertEqual(pair("grab the purple gem with the primary button, slide it until its centre "
                              "lies within the yellow ring and let go",
                              "move as many purple gems as possible into the yellow ring"),
                         ("purple", "yellow"))
        self.assertEqual(pair("press and hold the left button on the square, move it to the center "
                              "of the ball, then release to score",
                              "put each blue square on the red ball"), ("blue", "red"))

    def test_no_unverified_conditions(self):
        for phrase in ("until the bell rings over", "until its center is outside",
                       "until its edge is inside", "when the clock reaches", "near"):
            other = DRAG.replace("until its center is inside", phrase)
            self.assertIsNone(pair(other, GOAL))
        for goal in (GOAL.replace("red", "orange"), GOAL.replace("blue", "green"),
                     GOAL.replace("square", "ring"), GOAL.replace("balls", "stars"),
                     "deliver as many blue squares as you can to the red ball",
                     GOAL + ". then reverse the order", GOAL + ". wait for the bell"):
            self.assertIsNone(pair(DRAG, goal))
        for other in (DRAG.replace("left", "right"), "never " + DRAG,
                      DRAG.replace("release", "do not release"), DRAG + " only after the bell"):
            self.assertIsNone(pair(other, GOAL))

    def test_handoff_after_release(self):
        player = Agent()
        info = dict(controls="tap space to begin. " + DRAG, description=GOAL,
                    width=480, height=320, fps=20, grid_frames=4, max_steps=200)
        title, field = picture(True), picture(False)

        def step(frame, image, tool=None, held=False):
            receipt = dict(tool=tool, ok=True, run_frame=frame-3, received_frame=frame-3,
                           frame=frame) if tool else {}
            obs = Observation(frame=frame, image=image, info=info, elapsed_s=frame/20,
                              frames=[(n/20, image) for n in range(frame-3, frame+1)],
                              held=dict(keys=["Space"] if held else [], buttons=[]), last_action=receipt)
            return player.step(obs, [])

        self.assertEqual(step(4, title).tool, "press_key")
        self.assertEqual(step(8, title, "press_key", True).tool, "skip")
        self.assertEqual(step(12, title, "skip").tool, "skip")
        move = step(16, field, "skip")
        self.assertEqual(move.tool, "drag")
        for name, value in zip(("x", "y", "x2", "y2"), (306, 190, 126, 106)):
            self.assertAlmostEqual(move.params[name], value, delta=3)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from agent import Agent, COLOR_NAME, pointer_phrases
    from directed import requested_pair
    from gga.protocol import Observation

    result = unittest.main(argv=["drop"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 4 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
