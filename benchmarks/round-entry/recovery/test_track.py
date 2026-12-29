"""Check the running surface and consecutive approaches on the two recorded cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image


def camera(role, stop):
    folder = args.lab / "pairs" / ("runner-" + role)

    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    pictures = json.loads((folder / "pictures.json").read_text())
    observations = []
    for line, pic in zip(requests[:stop // 4], pictures[:stop // 4], strict=True):
        packet = json.loads(line)
        frame = packet["frame"]
        assert frame == pic["frame"] == 4 * (len(observations) + 1) and not packet["history"]
        frames = [(t, jpeg(key)) for t, key in pic["recent"]]
        assert len(frames) == 4 and frames[-1][1] == jpeg(pic["image"])
        observations.append(Observation(frame=frame, elapsed_s=pic["seconds"], frames=frames,
                                        image=frames[-1][1], held=pic["held"], **packet["fields"]))
    assert observations[-1].frame == stop
    return observations


def takeoffs(observations):
    player = agent.Agent()
    sdk = Inputs(SimpleNamespace(viewport=(640, 400)))
    scheduled = []
    for obs in observations:
        reply = player.step(obs, tools(640, 400))
        if obs.frame == 4:
            assert (reply.tool, reply.params) == ("press_key", {"key": "Space"})
        elif reply.tool != "skip":
            assert reply.tool == "sequence"
            sdk.check_static(reply.tool, reply.params)
            steps = sdk.steps(reply.tool, reply.params)
            starts, _, _ = schedule(steps, obs.frame + obs.info["grid_frames"], set(), set())
            jump, = [t for t, step in zip(starts, steps, strict=True) if step["keys"] == ["Space"]]
            assert not steps[-1]["keys"]
            scheduled.append((jump, starts[-1] - jump))
    return scheduled


class Track(unittest.TestCase):
    def test_feet_below_scenery(self):
        first, second = camera("trial", 16)[-2:]
        for obs in (first, second):
            floor, boxes = agent.runner_objects(agent.game_thumbnail(obs.image, 384))
            # In the full-size pictures, the skyline ends at 259 and the track starts at 308.
            self.assertAlmostEqual(floor, 308 * 384 / 640, delta=1)
            self.assertEqual(len(boxes), 2)
            self.assertTrue(all(0 <= floor - b <= 3 for _, _, _, b in boxes))

    def test_takeoff_matches_positive_control(self):
        proof = camera("proof", 36)
        self.assertEqual(proof[-1].held["keys"], ["Space"])
        self.assertTrue(proof[-1].last_action["ok"])
        for role in ("proof", "trial"):
            with self.subTest(role=role):
                actions = takeoffs(camera(role, 28))
                self.assertEqual(len(actions), 1)
                jump, duration = actions[0]
                tap = proof[-1].program[0]
                self.assertAlmostEqual(jump, tap["start_frame"], delta=1)
                self.assertEqual(duration, tap["end_frame"] - tap["start_frame"])

    def test_next_approach_after_landing(self):
        # The control jumps on frame 36. The next obstacle reaches the actor by frame 88.
        runner = agent.Runner("Space")
        launches = []
        for obs in camera("proof", 88)[8:]:
            tool, params = runner.decide(agent.game_thumbnail(obs.image, 384), obs)
            if tool != "skip":
                self.assertEqual(tool, "sequence")
                self.assertFalse(params["steps"][-1]["keys"])
                launches.append(obs.frame)
        self.assertEqual(len(launches), 1)
        self.assertTrue(60 <= launches[0] <= 80)

    def test_approaching_static_and_retreating_rocks(self):
        observations = camera("trial", 36)[2:]
        pictures = [agent.game_thumbnail(obs.image, 384) for obs in observations]
        for flip in (False, True):
            for order, expected in ((pictures, ["sequence"]), (pictures[::-1], []),
                                    ([pictures[-1]] * len(pictures), [])):
                runner = agent.Runner("Space")
                actions = []
                for obs, picture in zip(observations, order, strict=True):
                    if flip:
                        picture = picture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    tool, _ = runner.decide(picture, obs)
                    if tool != "skip":
                        actions.append(tool)
                self.assertEqual(actions, expected)

    def test_confirmed_start_and_released_key(self):
        for state in ("refused", "held", "pending"):
            with self.subTest(state=state):
                observations = camera("trial", 28)
                if state == "refused":
                    observations[1].last_action["ok"] = False
                elif state == "held":
                    observations[-1].held["keys"] = ["Space"]
                else:
                    observations[-1].program_left_s = .1
                self.assertEqual(takeoffs(observations), [])

    def test_ambiguous_anchor(self):
        runner = agent.Runner("Space")
        for obs in camera("trial", 36)[2:]:
            image = agent.game_thumbnail(obs.image, 384)
            image.paste(image.crop((40, 152, 78, 185)), (300, 152))
            self.assertEqual(runner.decide(image, obs), ("skip", {}))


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

    result = unittest.main(argv=["track"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 6 or result.skipped:
        sys.exit(1)
    pins = {"agent.py": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
