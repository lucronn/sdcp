"""Verify a shared start key, the changed legend and the first moving obstacle."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image


def packets(role="trial", count=8):
    folder = args.lab / "pairs" / ("runner-" + role)
    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    photos = json.loads((folder / "pictures.json").read_bytes())
    observations = []
    for i in range(count):
        request, photo = json.loads(requests[i]), photos[i]
        assert not request["history"] and photo["image"] == photo["recent"][-1][1]
        assert photo["frame"] == request["frame"] == (i + 1) * 4
        frames = []
        for timestamp, key in photo["recent"]:
            raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            frames.append((timestamp, raw))
        observations.append(Observation(frame=request["frame"], elapsed_s=photo["seconds"], frames=frames,
                                        image=frames[-1][1], held=photo["held"], **request["fields"]))
    return observations


def step(player, obs):
    response = player.step(obs, tools(640, 400))
    return response.tool, validate(response.tool, response.params, 640, 400)


class MovingRunner(unittest.TestCase):
    def first_jump(self, stream):
        player = agent.Agent()
        self.assertEqual(step(player, stream[0]), ("press_key", {"key": "Space"}))
        for obs in stream[1:-1]:
            self.assertEqual(step(player, obs), ("skip", {}))
        return step(player, stream[-1])

    def test_first_takeoff_against_control(self):
        control = packets("proof", 10)[-1]
        tap = control.program[0]
        self.assertEqual(tap["keys"], control.held["keys"])
        self.assertEqual(tap["keys"], ["Space"])
        sdk = Inputs(SimpleNamespace(viewport=(640, 400)))
        for role in ("trial", "proof"):
            # The queued jump is the first departure from each recorded input prefix.
            stream = packets(role)
            self.assertEqual(stream[1].program[0]["keys"], ["Space"])
            self.assertEqual([o.last_action["tool"] for o in stream[1:]], ["press_key"] + ["skip"] * 6)
            tool, params = self.first_jump(stream)
            self.assertEqual(tool, "sequence")
            sdk.check_static(tool, params)
            steps = sdk.steps(tool, params)
            last = stream[-1]
            starts, _, _ = schedule(steps, last.frame + last.info["grid_frames"], set(), set())
            jump, = [t for t, s in zip(starts, steps, strict=True) if s["keys"] == ["Space"]]
            self.assertAlmostEqual(jump, tap["start_frame"], delta=1)
            self.assertEqual(starts[-1] - jump, tap["end_frame"] - tap["start_frame"])
            self.assertEqual(steps[-1], {"keys": [], "duration_frames": 0})

    def test_different_actor_and_consequence(self):
        for motion in ("He runs by himself.", "The rider moves on her own.", "They move by themselves."):
            stream = packets()
            for obs in stream:
                obs.info.update(description=motion + " A collision costs a point but does not stop the race.",
                                controls="Tap Space to start. Tap Space again to jump.")
            self.assertEqual(self.first_jump(stream)[0], "sequence")

    def test_changed_footer(self):
        player = agent.Agent()
        launch, pending, active = packets(count=3)
        step(player, launch)
        entry = player.unfamiliar.entry
        self.assertTrue(entry.shared_jump)
        self.assertFalse(entry.jump_label)
        self.assertGreaterEqual(entry.footer[1], .8)
        step(player, pending)
        self.assertEqual(step(player, active), ("skip", {}))
        self.assertIsNone(player.unfamiliar.entry)
        self.assertEqual(player.unfamiliar.runner.previous_time, active.elapsed_s)

    def test_unchanged_footer_despite_motion(self):
        player = agent.Agent()
        launch, pending, active = packets(count=3)
        step(player, launch)
        step(player, pending)
        with Image.open(BytesIO(launch.image)) as title:
            caption = title.crop((0, 336, 640, 400))
        frames = []
        for t, jpeg in active.frames:
            with Image.open(BytesIO(jpeg)) as scene:
                scene.paste(caption, (0, 336))
                out = BytesIO()
                scene.save(out, "JPEG", quality=95)
                frames.append((t, out.getvalue()))
        active.frames, active.image = frames, frames[-1][1]
        self.assertTrue(agent.key_prompt(active.image, "Space"))
        self.assertEqual(step(player, active), ("skip", {}))
        self.assertIsNotNone(player.unfamiliar.entry)

    def test_visible_footprints(self):
        for obs in packets()[2:]:
            floor, boxes = agent.runner_objects(agent.game_thumbnail(obs.image, 384))
            self.assertAlmostEqual(floor, 320 * 384 / 640, delta=1)
            self.assertGreaterEqual(len(boxes), 2)
            self.assertTrue(all(0 < floor - b <= 3 for l, t, r, b in boxes))
            self.assertEqual(sum(l < 72 < r for l, t, r, b in boxes), 1)

    def test_mirrored_static_or_retreating(self):
        observations = packets()[2:]
        images = [agent.game_thumbnail(obs.image, 384) for obs in observations]
        for mirror in (False, True):
            for sequence, expected in ((images, ["sequence"]), (images[::-1], []),
                                       ([images[-1]] * len(images), [])):
                runner = agent.Runner("Space")
                actions = []
                for obs, image in zip(observations, sequence, strict=True):
                    if mirror:
                        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    action, _ = runner.decide(image, obs)
                    if action != "skip":
                        actions.append(action)
                self.assertEqual(actions, expected)

    def test_ambiguous_actor(self):
        runner = agent.Runner("Space")
        for obs in packets()[2:]:
            image = agent.game_thumbnail(obs.image, 384)
            image.paste(image.crop((40, 154, 100, 192)), (270, 154))
            self.assertEqual(runner.decide(image, obs), ("skip", {}))
            self.assertIsNone(runner.anchor)

    def test_missing_failed_or_stale_receipt(self):
        for fault in ("missing", "refused", "stale"):
            stream = packets()
            if fault == "missing":
                stream[1].last_action = {}
            elif fault == "refused":
                stream[1].last_action["ok"] = False
            else:
                stream[-1].last_action = stream[-2].last_action
            self.assertEqual(self.first_jump(stream), ("skip", {}))

    def test_incomplete_motion_or_pending_input(self):
        for fault in ("held", "queued", "gap", "stale", "still"):
            stream = packets()
            obs = stream[-1]
            if fault == "held":
                obs.held["keys"] = ["Space"]
            elif fault == "queued":
                obs.program_left_s = .1
            elif fault == "gap":
                obs.frames.pop(1)
            elif fault == "stale":
                obs.frames[-1] = stream[-2].frames[-1]
            else:
                obs.frames = [(t, obs.image) for t, _ in obs.frames]
            self.assertEqual(self.first_jump(stream), ("skip", {}))

    def test_conflicting_or_restricted_controls(self):
        for restriction in ("Space is disabled.", "Press Enter to begin.", "Wait for the bell."):
            launch, = packets(count=1)
            launch.info["description"] += " " + restriction
            self.assertEqual(step(agent.Agent(), launch), ("skip", {}))
        for restriction in ("You must not jump.", "Use W to jump.", "Use Space to crouch.",
                            "Only jump when the lamp is green."):
            stream = packets()
            for obs in stream:
                obs.info["description"] += " " + restriction
            self.assertEqual(self.first_jump(stream), ("skip", {}))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.inputs import Inputs, schedule
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["runner"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.skipped or result.testsRun != 10:
        sys.exit(1)
    modules = {"agent.py": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=modules, tests=result.testsRun, passed=True), indent=2), file=stream)
