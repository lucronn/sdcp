"""Exercise one shared start and jump key on the recorded runner cameras."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw, ImageFont


def opening(role):
    folder = args.lab / "pairs" / ("runner-" + role)

    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    pictures = json.loads((folder / "pictures.json").read_text())
    packets = (folder / "camera-requests.jsonl").read_text().splitlines()
    for i in range(9):
        pic, request = pictures[i], json.loads(packets[i])
        assert pic["frame"] == request["frame"] == 4 * (i + 1) and not request["history"]
        frames = [(t, jpeg(key)) for t, key in pic["recent"]]
        assert frames[-1][1] == jpeg(pic["image"])
        yield Observation(frame=pic["frame"], elapsed_s=pic["seconds"], frames=frames,
                          image=frames[-1][1], held=pic["held"], **request["fields"])


def play(observations):
    player = agent.Agent()
    replies = [player.step(obs, tools(640, 400)) for obs in observations]
    return player.unfamiliar, replies


class SharedJump(unittest.TestCase):
    def test_real_key_among_scenery(self):
        first = next(opening("trial"))
        prompts = agent.key_prompt(first.image, "Space", positions=True)
        self.assertTrue(prompts)
        self.assertEqual(len(prompts), 1)
        self.assertFalse(agent.key_prompt(first.image, "Enter"))
        game, (reply,) = play([first])
        self.assertEqual((reply.tool, reply.params), ("press_key", {"key": "Space"}))
        self.assertTrue(game.entry.shared_jump)
        self.assertEqual(game.runner.key, "Space")

    def test_competing_printed_key(self):
        first = next(opening("trial"))
        with Image.open(BytesIO(first.image)) as image:
            draw = ImageDraw.Draw(image)
            draw.rectangle((180, 138, 460, 205), "black")
            draw.text((320, 170), "Enter", font=ImageFont.load_default(size=28), anchor="mm", fill="white")
            out = BytesIO()
            image.save(out, "JPEG", quality=95)
        first.image = out.getvalue()
        first.frames = [(t, first.image) for t, _ in first.frames]
        self.assertFalse(agent.key_prompt(first.image, "Space"))
        self.assertEqual(play([first])[1][0].tool, "skip")

    def test_restricted_or_contradictory_instructions(self):
        for constraint in ("Do not start yet.", "Wait for the bell.", "Press Enter to start."):
            with self.subTest(constraint=constraint):
                first = next(opening("trial"))
                first.info["description"] = constraint + " " + first.info["description"]
                self.assertEqual(play([first])[1][0].tool, "skip")

    def test_needs_receipt_release_and_change(self):
        for condition in ("refused", "held", "pending", "unchanged"):
            with self.subTest(condition=condition):
                first, pending, active = list(opening("proof"))[:3]
                if condition == "refused":
                    pending.last_action["ok"] = False
                elif condition == "held":
                    active.held["keys"] = ["Space"]
                elif condition == "pending":
                    active.program_left_s = .05
                else:
                    active.image = first.image
                    active.frames = [(t, first.image) for t, _ in active.frames]
                game, replies = play([first, pending, active])
                self.assertEqual([r.tool for r in replies], ["press_key", "skip", "skip"])
                self.assertIsNotNone(game.entry)

    def test_already_running(self):
        active = list(opening("proof"))[2:]
        self.assertTrue(agent.key_prompt(active[0].image, "Space"))
        self.assertTrue(all(r.tool == "skip" for r in play(active)[1]))

    def test_jump_from_camera_motion(self):
        observations = list(opening("proof"))
        # Compare the queued jump with the photographed positive control.
        takeoff, = [o.frame for o in observations[2:] if "Space" in o.held["keys"]]
        game, replies = play(observations[:7])
        self.assertEqual([r.tool for r in replies], ["press_key"] + ["skip"] * 5 + ["sequence"])
        self.assertIsNone(game.entry)
        reply = replies[-1]
        sdk = Inputs(SimpleNamespace(viewport=(640, 400)))
        sdk.check_static(reply.tool, reply.params)
        steps = sdk.steps(reply.tool, reply.params)
        starts, _, _ = schedule(steps, observations[6].frame + 4, set(), set())
        jump, = [t for t, step in zip(starts, steps, strict=True) if step["keys"] == ["Space"]]
        self.assertAlmostEqual(jump, takeoff, delta=1)
        self.assertFalse(steps[-1]["keys"])

    def test_motion_and_direction(self):
        images = [agent.game_thumbnail(o.image, 384) for o in list(opening("proof"))[2:7]]
        for mirror in (False, True):
            for order, expected in ((images, ["sequence"]), (images[::-1], []), (images[:1] * 5, [])):
                runner = agent.Runner("Space")
                actions = []
                for i, frame in enumerate(order, 1):
                    if mirror:
                        frame = frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    obs = Observation(frame=i * 4, elapsed_s=i / 5, image=b"", info=dict(fps=20, grid_frames=4))
                    tool, _ = runner.decide(frame, obs)
                    if tool != "skip":
                        actions.append(tool)
                self.assertEqual(actions, expected)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.inputs import Inputs, schedule
    from gga.protocol import Observation, tools

    result = unittest.main(argv=["jump"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 7 or result.skipped:
        sys.exit(1)
    pins = {"agent.py": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
