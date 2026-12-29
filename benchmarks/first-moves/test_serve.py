"""Check opening, motion and re-serve decisions on camera strips and simple courts."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


def camera(folder):
    pictures = json.loads((folder / "pictures.json").read_bytes())
    requests = map(json.loads, (folder / "camera-requests.jsonl").read_bytes().splitlines())
    for picture, request in zip(pictures, requests, strict=True):
        frames = []
        for seconds, digest in picture["recent"]:
            data = (folder / "pictures" / f"{digest}.jpg").read_bytes()
            if sha256(data).hexdigest() != digest:
                raise ValueError("Camera image mismatch")
            frames.append((seconds, data))
        if picture["frame"] != request["frame"] or picture["image"] != picture["recent"][-1][1]:
            raise ValueError("Camera frame mismatch")
        yield Observation(frame=picture["frame"], elapsed_s=picture["seconds"], frames=frames,
                          image=frames[-1][1], held=picture["held"], **request["fields"])


def play(player, obs):
    size = obs.info["width"], obs.info["height"]
    action = player.step(obs, tools(*size))
    validate(action.tool, action.params, *size)
    return action.tool, action.params


def court(guards=(20,), balls=(78,), dx=0):
    image = Image.new("RGB", (480, 300), "#112233")
    draw = ImageDraw.Draw(image)
    for x in guards:
        draw.rectangle((x, 125, x + 9, 184), fill="yellow")
    for y in balls:
        draw.ellipse((246 + dx, y, 260 + dx, y + 14), fill="white")
    buf = BytesIO()
    image.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def opening(controls="Hold ↑ or ↓.", rule="Move to serve.", **scene):
    jpeg = court(**scene)
    info = dict(width=480, height=300, fps=20, grid_frames=4, controls=controls,
                description="Catch the ball with your left paddle. " + rule)
    return Observation(frame=4, elapsed_s=.2, frames=[(n / 20, jpeg) for n in range(1, 5)],
                       image=jpeg, info=info, held={}, last_action={}, program=[], program_left_s=0)


class ServeChecks(unittest.TestCase):
    def assert_stroke(self, action, key):
        tool, params = action
        self.assertEqual(tool, "hold_keys")
        self.assertEqual(params["keys"], [key])
        self.assertIn(params["duration_ms"], (50, 100, 150))

    def test_ordinary_move(self):
        for controls, rule in (("Hold ↑ or ↓.", "Move to serve."),
                               ("Use the up and down arrows.", "The first movement begins play."),
                               ("ArrowUp / ArrowDown.", "Either arrow launches the ball.")):
            with self.subTest(controls=controls):
                self.assert_stroke(play(Agent(), opening(controls, rule)), "ArrowUp")
        self.assert_stroke(play(Agent(), opening(balls=(220,))), "ArrowDown")

    def test_insufficient_evidence(self):
        for scene in (dict(guards=()), dict(guards=(20, 445)), dict(balls=()), dict(balls=(78, 200))):
            with self.subTest(scene=scene):
                self.assertEqual(play(Agent(), opening(**scene)), ("skip", {}))
        obs = opening()
        obs.frames[0] = (.05, court(dx=10))
        self.assertEqual(play(Agent(), obs), ("skip", {}))
        obs.frames = obs.frames[1:]
        self.assertEqual(play(Agent(), obs), ("skip", {}))

    def test_contradictions(self):
        for rule in ("", "Never move to serve.", "Move after the serve.", "Move to serve. Space serves.",
                     "Move to serve. The arrow keys are disabled.", "Do not move. Move to serve."):
            with self.subTest(rule=rule):
                self.assertEqual(play(Agent(), opening(rule=rule)), ("skip", {}))

    def test_pending_or_failed_input(self):
        for state in (dict(held={"keys": ["ArrowUp"]}), dict(held={"buttons": ["left"]}),
                      dict(program_left_s=.2), dict(last_action={"ok": False, "frame": 4}),
                      dict(last_action={"ok": True, "frame": 4, "replaced": True}),
                      dict(last_action={"ok": True, "frame": 4, "dropped": [{"code": "input_failed"}]})):
            obs = opening()
            for field, value in state.items():
                setattr(obs, field, value)
            with self.subTest(state=state):
                self.assertEqual(play(Agent(), obs), ("skip", {}))

    def test_one_stroke_on_unchanged_pictures(self):
        player = Agent()
        actions = [play(player, obs) for obs in camera(archive / "fresh/pairs/volley-trial")]
        self.assert_stroke(actions[0], "ArrowLeft")
        self.assertEqual(actions[1:], [("skip", {})] * 148)

    def test_equivalent_instructions_on_recorded_court(self):
        briefs = (
            ("Keep the ball in play by catching it on the paddle at the bottom of the court.",
             "Press the left or right arrow to serve. Hold either key to move the paddle."),
            ("Slide your paddle along the bottom to catch the ball as it falls.",
             "Hold ← or → to move. Your first press serves the ball."),
        )
        for goal, controls in briefs:
            with self.subTest(controls=controls):
                player = Agent()
                recording = camera(archive / "fresh/pairs/volley-trial")
                initial, acknowledged, unchanged = next(recording), next(recording), next(recording)
                for obs in (initial, acknowledged, unchanged):
                    obs.info.update(description=goal, controls=controls)
                stroke = play(player, initial)
                self.assert_stroke(stroke, "ArrowLeft")
                acknowledged.last_action.update(tool="hold_keys")
                acknowledged.held.update(keys=stroke[1]["keys"])
                acknowledged.program_left_s = stroke[1]["duration_ms"] / 1000
                self.assertEqual(play(player, acknowledged), ("skip", {}))
                self.assertEqual(play(player, unchanged), ("skip", {}))

    def test_continue_and_serve_after_miss(self):
        player = Agent()
        actions = {obs.frame: play(player, obs) for obs in camera(archive / "fresh/pairs/volley-proof")}
        self.assert_stroke(actions[4], "ArrowLeft")
        # The recorded long opening hold is still pending through frame 20.
        for frame in range(8, 24, 4):
            self.assertEqual(actions[frame], ("skip", {}))
        self.assert_stroke(actions[48], "ArrowRight")
        self.assert_stroke(actions[96], "ArrowLeft")
        self.assertTrue(all(action == ("skip", {}) for frame, action in actions.items() if frame > 96))

    def test_preserve_automatic_launch(self):
        player = Agent()
        folder = archive / "known/pairs/rally-trial"
        turns = (folder / "turns.jsonl").read_bytes().splitlines()
        self.assertEqual(len(turns), 149)
        for obs, turn in zip(camera(folder), map(json.loads, turns), strict=True):
            self.assertEqual(play(player, obs), (turn["tool"], turn["params"]), obs.frame)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("modules", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("--archive", type=Path)
    args = cli.parse_args()
    archive = args.archive or args.modules.parent / "archive"
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    from agent import Agent
    from gga.protocol import Observation, tools, validate
    unittest.main(argv=[sys.argv[0]], verbosity=2)
