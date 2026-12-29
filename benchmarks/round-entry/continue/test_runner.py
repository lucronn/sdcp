"""Reconcile a shared start key with the gameplay hint shown in its place."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image


def packets(role="trial"):
    folder = args.lab / "pairs" / ("runner-" + role)
    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    photos = json.loads((folder / "pictures.json").read_bytes())
    for i, photo in enumerate(photos[:9]):
        request = json.loads(requests[i])
        assert not request["history"] and photo["image"] == photo["recent"][-1][1]
        assert photo["frame"] == request["frame"] == (i + 1) * 4
        frames = []
        for timestamp, key in photo["recent"]:
            raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            frames.append((timestamp, raw))
        yield Observation(frame=request["frame"], elapsed_s=photo["seconds"], frames=frames,
                          image=frames[-1][1], held=photo["held"], **request["fields"])


def step(player, obs):
    response = player.step(obs, tools(640, 400))
    return response.tool, validate(response.tool, response.params, 640, 400)


class SharedControl(unittest.TestCase):
    def expect_jump(self, role="trial", directions=None):
        player = agent.Agent()
        for obs in packets(role):
            if directions:
                obs.info.update(directions)
            tool, params = step(player, obs)
            if obs.frame == 4:
                self.assertEqual((tool, params), ("press_key", {"key": "Space"}))
            elif obs.frame < 36:
                self.assertEqual(tool, "skip")
            else:
                self.assertEqual(tool, "sequence")
                steps = params["steps"]
                self.assertEqual([s["keys"] for s in steps if s["keys"]], [["Space"]])
                self.assertEqual(steps[-1], {"keys": [], "duration_frames": 0})
                self.assertLess(sum(s["duration_frames"] for s in steps[:-1] if not s["keys"]), 4)

    def test_recorded_first_obstacle(self):
        self.expect_jump()
        self.expect_jump("proof")

    def test_sides_of_instruction_can_move(self):
        self.expect_jump(directions=dict(
            description="Jump over each obstacle as the runner sets the pace. Send your runner off with Space.",
            controls="Tap Space again as each obstacle approaches."))

    def test_declarative_motion(self):
        self.expect_jump(directions=dict(
            description="The character moves forward automatically. Jump each barrier.",
            controls="Get going with a tap of the space bar. Tap Space to jump."))

    def test_same_key_different_caption(self):
        launch, _, play = list(packets())[:3]
        first, = agent.key_prompt(launch.image, "Space", positions=True)
        later, = agent.key_prompt(play.image, "Space", positions=True)
        self.assertLess(later[0], first[2])
        with Image.open(BytesIO(launch.image)) as title, Image.open(BytesIO(play.image)) as active:
            self.assertFalse(agent.jump_hint(title, first))
            self.assertTrue(agent.jump_hint(active, later))

    def test_static_playfield(self):
        player = agent.Agent()
        launch, pending, active = list(packets())[:3]
        step(player, launch)
        step(player, pending)
        active.frames = [(t, active.image) for t, _ in active.frames]
        self.assertEqual(step(player, active)[0], "skip")
        self.assertIsNotNone(player.unfamiliar.entry)

    def test_identical_title(self):
        player = agent.Agent()
        launch, pending, active = list(packets())[:3]
        step(player, launch)
        step(player, pending)
        active.image = launch.image
        active.frames[-1] = (active.elapsed_s, active.image)
        self.assertEqual(step(player, active)[0], "skip")
        self.assertIsNotNone(player.unfamiliar.entry)

    def test_no_confirmation(self):
        for fault in ("failed", "gap", "held"):
            player = agent.Agent()
            launch, pending, active = list(packets())[:3]
            step(player, launch)
            if fault == "failed":
                pending.last_action["ok"] = False
            elif fault == "gap":
                active.frames.pop(1)
            else:
                active.held["keys"] = ["Space"]
            self.assertEqual(step(player, pending)[0], "skip")
            self.assertEqual(step(player, active)[0], "skip")
            self.assertIsNotNone(player.unfamiliar.entry)

    def test_qualified_or_blocked_departures(self):
        for clause in ("Send the runner off with Space only if given permission.",
                       "Do not send the runner off with Space.",
                       "After the bell, get moving with a press of Space.",
                       "The course is closed. Send the runner off with Space.",
                       "Get moving with a press of Space. Wait for permission before starting."):
            obs = next(packets())
            obs.info.update(description="Run automatically and jump each obstacle.",
                            controls=clause + " Tap Space to jump.")
            self.assertEqual(step(agent.Agent(), obs)[0], "skip", clause)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["runner"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.skipped or result.testsRun != 8:
        sys.exit(1)
    modules = {"agent.py": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=modules, tests=result.testsRun, passed=True), indent=2), file=stream)
