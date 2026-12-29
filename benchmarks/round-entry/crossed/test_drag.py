"""Replay contrasting key captions, a geometric drop and the ensuing relocation."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import ImageDraw, ImageFont


def add_competing_key(image):
    draw = ImageDraw.Draw(image)
    draw.rectangle((211, 102, 412, 145), fill="#fdeb84")
    draw.text((225, 104), "Enter", font=ImageFont.load_default(size=24), fill="#121327")


class CaptionTests(unittest.TestCase):
    def test_idle_trial_has_one_launch(self):
        packets = opening("trial", 6)
        self.assertTrue(all(p.image == packets[0].image for p in packets))
        moves = replies(packets)
        self.assertEqual([m.tool for m in moves], ["press_key"] + ["skip"] * 5)
        self.assertEqual(moves[0].params, {"key": "Space"})

    def test_caption_and_clutter(self):
        first, _, active = opening("proof", 3)
        self.assertTrue(agent.key_prompt(first.image, "Space"))
        self.assertFalse(agent.key_prompt(first.image, "Enter"))
        self.assertEqual(endpoints(first.image), endpoints(active.image))
        for key in ("Space", "Enter"):
            self.assertFalse(agent.key_prompt(active.image, key))
        for prompt in ("Press Space to begin.", "Press and release Space to start."):
            with self.subTest(prompt=prompt):
                packets = opening("proof", 3)
                for obs in packets:
                    goal = obs.info["description"].split(". ", 1)[1]
                    obs.info["description"] = prompt + " " + goal
                self.assertEqual([m.tool for m in replies(packets)], ["press_key", "skip", "drag"])

    def test_complete_caption_required(self):
        for region in ((396, 33, 495, 65), (494, 33, 527, 65), (524, 33, 580, 65)):
            with self.subTest(region=region):
                first, = opening("trial", 1)
                edit_opening(first, lambda image: image.paste(image.getpixel((370, 44)), region))
                self.assertEqual(replies([first])[0].tool, "skip")

    def test_other_visible_key(self):
        first, = opening("trial", 1)
        edit_opening(first, add_competing_key)
        self.assertFalse(agent.key_prompt(first.image, "Space"))
        self.assertFalse(agent.key_prompt(first.image, "Enter"))
        self.assertEqual(replies([first])[0].tool, "skip")
        packets = opening("proof", 3)
        edit_opening(packets[2], add_competing_key)
        self.assertEqual(replies(packets)[2].tool, "skip")

    def test_camera_moves_through_release(self):
        packets = opening("proof", 14)
        self.assertTrue(packets[1].last_action["ok"])
        self.assertEqual(packets[1].held["keys"], ["Space"])
        self.assertFalse(packets[2].held["keys"])
        self.assertTrue(all(p.held["buttons"] == ["left"] for p in packets[4:9]))
        self.assertFalse(packets[9].held["buttons"])
        self.assertEqual(packets[9].held["pointer"], [481, 182])
        # The recorded controller starts dragging one grid later. Compare
        # decisions on its pictures, without attributing a score to the replay.
        events = [(p.frame, m.tool, m.params) for p, m in zip(packets, replies(packets))
                  if m.tool != "skip"]
        self.assertEqual(events, [
            (4, "press_key", {"key": "Space"}),
            (12, "drag", dict(x=146, y=250, x2=481, y2=182)),
            (44, "drag", dict(x=501, y=275, x2=227, y2=166)),
        ])

    def test_conflicting_instructions(self):
        for field, old, new in (
            ("description", "Space", "Enter"),
            ("description", "Space", "Space or Enter"),
            ("description", "Tap", "After the signal, tap"),
            ("description", "red ball to the blue square", "blue square to the red ball"),
            ("description", "blue square", "green square"),
            ("controls", "left", "right"),
            ("controls", "of the ball", "of the square"),
            ("controls", "inside the square", "inside the ring"),
            ("controls", "inside the square", "inside the square after the bell"),
            ("controls", "inside", "outside"),
        ):
            with self.subTest(new=new):
                packets = opening("proof", 3)
                for p in packets:
                    self.assertIn(old, p.info[field])
                    p.info[field] = p.info[field].replace(old, new)
                self.assertTrue(all(m.tool == "skip" for m in replies(packets)))

    def test_unknown_container_and_reversed_mentions(self):
        control = ("hold the primary mouse button on the purple parcel and drag it into the yellow alcove. "
                   "release with its centre inside the alcove to score.")
        goal = "the yellow alcove receives the purple parcel."
        instruction = agent.pointer_phrases(control, goal)
        self.assertEqual(directed.requested_pair(*instruction, agent.COLOR_NAME), ("purple", "yellow"))
        for wrong in ("purple parcel", "yellow basket", "orange alcove"):
            with self.subTest(wrong=wrong):
                instruction = agent.pointer_phrases(control, goal.replace("yellow alcove", wrong))
                self.assertIsNone(directed.requested_pair(*instruction, agent.COLOR_NAME))

    def test_release_requires_current_evidence(self):
        for fault in ("stale receipt", "pending", "held", "missing", "repeated", "old title"):
            with self.subTest(fault=fault):
                first, held, active = opening("proof", 3)
                if fault == "stale receipt":
                    held.last_action["frame"] -= 4
                elif fault == "pending":
                    active.program_left_s = .05
                elif fault == "held":
                    active.held["keys"] = ["Space"]
                elif fault == "missing":
                    active.frames.pop(0)
                elif fault == "repeated":
                    active.frames[1] = active.frames[0]
                else:
                    active.frames[0] = (active.frames[0][0], first.image)
                self.assertEqual(replies([first, held, active])[2].tool, "skip")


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

    suite = Path(__file__).resolve().parents[1]
    replay = run_path(str(suite / "visible/test_drop.py"), init_globals=dict(
        args=args, Observation=Observation, tools=tools, agent=agent, directed=directed))
    opening, replies, endpoints = replay["opening"], replay["replies"], replay["endpoints"]
    edit_opening = run_path(str(suite / "recovery/test_delivery.py"))["edit_opening"]
    result = unittest.main(argv=["drag"], verbosity=2, exit=False).result
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    passed = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
