"""Replay a captioned start, its receipt, and two camera-confirmed deliveries."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


def edit_opening(obs, edit):
    with Image.open(BytesIO(obs.image)) as image:
        edit(image)
        out = BytesIO()
        image.save(out, "JPEG", quality=95)
    obs.image = out.getvalue()
    obs.frames = [(t, obs.image) for t, _ in obs.frames]


class DeliveryTests(unittest.TestCase):
    def test_waiting_camera(self):
        moves = replies(opening("trial", 4))
        self.assertEqual([m.tool for m in moves], ["press_key", "skip", "skip", "skip"])
        self.assertEqual(moves[0].params, {"key": "Space"})

    def test_released_key_and_relocated_pair(self):
        packets = opening("proof", 11)
        self.assertEqual(packets[1].held["keys"], ["Space"])
        self.assertTrue(packets[1].last_action["ok"])
        self.assertFalse(packets[2].held["keys"])
        moves = replies(packets)
        self.assertEqual([m.tool for m in moves], ["press_key", "skip", "drag"] + ["skip"] * 7 + ["drag"])
        self.assertEqual(moves[0].params, {"key": "Space"})
        for move, points in ((moves[2], (162, 258, 470, 170)), (moves[10], (497, 290, 218, 157))):
            for key, position in zip(("x", "y", "x2", "y2"), points, strict=True):
                self.assertAlmostEqual(move.params[key], position, delta=3)

    def test_needs_acknowledgment_release_and_fresh_pair(self):
        for cause in ("refused", "held", "pending", "old", "changed"):
            with self.subTest(cause=cause):
                first, receipt, active = opening("proof", 3)
                if cause == "refused":
                    receipt.last_action["ok"] = False
                elif cause == "held":
                    active.held["keys"] = ["Space"]
                elif cause == "pending":
                    active.program_left_s = .05
                elif cause == "old":
                    active.frames = first.frames
                    active.image = first.image
                else:
                    active.frames[0] = (active.frames[0][0], first.image)
                moves = replies([first, receipt, active])
                self.assertEqual([m.tool for m in moves], ["press_key", "skip", "skip"])

    def test_missing_caption_or_key(self):
        for box in ((196, 247, 312, 299), (322, 258, 346, 291), (347, 258, 392, 291), (395, 258, 440, 291)):
            with self.subTest(box=box):
                first, = opening("trial", 1)
                edit_opening(first, lambda image: image.paste(image.getpixel((180, 250)), box))
                self.assertEqual(replies([first])[0].tool, "skip")

    def test_keycap_requires_one_matching_key(self):
        def move_key(image):
            draw = ImageDraw.Draw(image)
            draw.rectangle((157, 241, 480, 310), fill="#0d3240")
            draw.rectangle((169, 250, 274, 296), fill="white")
            draw.text((222, 272), "Enter", font=ImageFont.load_default(size=24), anchor="mm", fill="black")
            draw.text((288, 272), "to  open  station", font=ImageFont.load_default(size=17), anchor="lm", fill="white")

        def add_key(image):
            draw = ImageDraw.Draw(image)
            draw.rectangle((183, 140, 453, 202), fill="black")
            draw.text((320, 170), "Enter", font=ImageFont.load_default(size=28), anchor="mm", fill="white")

        first, = opening("trial", 1)
        edit_opening(first, add_key)
        self.assertEqual(replies([first])[0].tool, "skip")

        first, = opening("trial", 1)
        edit_opening(first, move_key)
        first.info["controls"] = first.info["controls"].replace("port", "station")
        self.assertEqual(replies([first])[0].tool, "skip")
        first.info["controls"] = first.info["controls"].replace("Space", "Enter")
        move, = replies([first])
        self.assertEqual((move.tool, move.params), ("press_key", {"key": "Enter"}))

    def test_wrong_or_conditional_instruction(self):
        for old, new in (("Space", "Enter"), ("Space", "Space or Enter"), ("Press", "After the bell, press"),
                         ("port", "settings"), ("port", "warehouse"), ("left", "right"),
                         ("inside", "outside"), ("inside", "inside when ready"), ("inside", "inside after the bell")):
            with self.subTest(new=new):
                first, = opening("trial", 1)
                first.info["controls"] = first.info["controls"].replace(old, new)
                self.assertEqual(replies([first])[0].tool, "skip")

    def test_conflicting_roles(self):
        for old, new in (("red pearls", "green pearls"), ("pearls", "hazards"), ("pearls", "squares"),
                         ("red ball", "red coin"), ("blue square", "blue circle"), ("blue", "orange"),
                         ("red ball on the blue square", "blue square on the red ball"),
                         ("to score", "if the bell rings to score")):
            with self.subTest(new=new):
                first, = opening("trial", 1)
                first.info["description"] = first.info["description"].replace(old, new)
                self.assertEqual(replies([first])[0].tool, "skip")

    def test_other_count_and_placement(self):
        controls = ("hold the primary button on the purple gem and drag it into the yellow ring, "
                    "then release it inside.")
        goal = ("tap enter to open the warehouse. move as many purple parcels as possible. "
                "drop the purple gem into the yellow ring to score and show the next pair.")
        play, objective, command = agent.entry_brief(*agent.game_instructions(controls, goal))
        self.assertEqual(command, (("press_key", "Enter"), True))
        gameplay = agent.pointer_gameplay(play, objective, command[0])
        self.assertEqual(directed.requested_pair(gameplay, objective, agent.COLOR_NAME), ("purple", "yellow"))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import directed
    from gga.protocol import Observation, tools

    prior = Path(__file__).resolve().parents[1] / "visible/test_drop.py"
    replay = run_path(str(prior), init_globals=dict(args=args, Observation=Observation, tools=tools, agent=agent))
    opening, replies = replay["opening"], replay["replies"]
    result = unittest.main(argv=["delivery"], verbosity=2, exit=False).result
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    passed = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
