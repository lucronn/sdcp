"""Replay a shared jump key whose instruction changes position on launch."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image


def opening(role):
    folder = args.lab / "pairs" / ("runner-" + role)

    def jpeg(key):
        image = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(image).hexdigest() == key
        return image

    pictures = json.loads((folder / "pictures.json").read_text())
    packets = (folder / "camera-requests.jsonl").read_text().splitlines()
    for i in range(8):
        pic, request = pictures[i], json.loads(packets[i])
        assert pic["frame"] == request["frame"] == 4 * (i + 1) and not request["history"]
        frames = [(t, jpeg(key)) for t, key in pic["recent"]]
        assert frames[-1][1] == jpeg(pic["image"])
        yield Observation(frame=pic["frame"], elapsed_s=pic["seconds"], frames=frames,
                          image=frames[-1][1], held=pic["held"], **request["fields"])


def run_entry(frames):
    player = agent.Agent()
    actions = [player.step(o, tools(640, 400)) for o in frames]
    return player.unfamiliar, actions


class LegendTests(unittest.TestCase):
    def test_relocated_key_and_first_jump(self):
        for role in ("proof", "trial"):
            with self.subTest(role=role):
                obs = list(opening(role))
                old, = agent.key_prompt(obs[0].image, "Space", positions=True)
                new, = agent.key_prompt(obs[2].image, "Space", positions=True)
                self.assertLess(new[2], old[0])
                self.assertGreaterEqual(min(old[1], new[1]), .8)
                game, replies = run_entry(obs)
                self.assertIsNone(game.entry)
                self.assertEqual([a.tool for a in replies], ["press_key"] + ["skip"] * 6 + ["sequence"])
                self.assertEqual(replies[0].params, {"key": "Space"})
                sdk = Inputs(SimpleNamespace(viewport=(640, 400)))
                sdk.check_static(replies[-1].tool, replies[-1].params)
                steps = sdk.steps(replies[-1].tool, replies[-1].params)
                starts, _, _ = schedule(steps, obs[-1].frame + 4, set(), set())
                takeoff, = [t for t, step in zip(starts, steps, strict=True) if step["keys"] == ["Space"]]
                self.assertEqual(takeoff, 39)
                self.assertFalse(steps[-1]["keys"])

    def test_needs_acceptance_and_release(self):
        for reason in ("held", "refused", "pending"):
            with self.subTest(reason=reason):
                first, pending, active = list(opening("trial"))[:3]
                if reason == "refused":
                    pending.last_action["ok"] = False
                elif reason == "held":
                    active.held["keys"] = ["Space"]
                else:
                    active.program_left_s = .05
                game, actions = run_entry([first, pending, active])
                self.assertIsNotNone(game.entry)
                self.assertEqual([a.tool for a in actions], ["press_key", "skip", "skip"])

    def test_frozen_playfield_does_not_establish_motion(self):
        first, pending, active = list(opening("trial"))[:3]
        active.frames = [(t, active.image) for t, _ in active.frames]
        self.assertIsNotNone(run_entry([first, pending, active])[0].entry)

    def test_scrolling_behind_the_same_caption(self):
        first, pending, active = list(opening("trial"))[:3]
        with Image.open(BytesIO(first.image)) as image:
            footer = image.crop((0, 340, 640, 400))

        def retain(jpeg):
            with Image.open(BytesIO(jpeg)) as image:
                image.paste(footer, (0, 340))
                out = BytesIO()
                image.save(out, format="JPEG", quality=95)
                return out.getvalue()

        active.frames = [(t, retain(jpeg)) for t, jpeg in active.frames]
        active.image = active.frames[-1][1]
        self.assertTrue(agent.key_prompt(active.image, "Space"))
        self.assertIsNotNone(run_entry([first, pending, active])[0].entry)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.inputs import Inputs, schedule
    from gga.protocol import Observation, tools

    result = unittest.main(argv=["legend"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 4 or result.skipped:
        sys.exit(1)
    pins = {"agent.py": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
