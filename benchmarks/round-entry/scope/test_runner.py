"""Check a persistent key legend and the first hurdle on recorded SDK cameras."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw


def opening(role):
    folder = args.lab / "pairs" / ("runner-" + role)

    def image(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    pictures = json.loads((folder / "pictures.json").read_text())
    for line, pic in zip(requests[:14], pictures[:14], strict=True):
        request = json.loads(line)
        assert request["frame"] == pic["frame"] and not request["history"]
        frames = [(t, image(key)) for t, key in pic["recent"]]
        assert frames[-1][1] == image(pic["image"])
        yield Observation(image=frames[-1][1], elapsed_s=pic["seconds"], frames=frames,
                          held=pic["held"], frame=pic["frame"], **request["fields"])


def proof_window(observations):
    # Measure the photographed rise and the interval of horizontal overlap
    # independently of the player's thumbnail detection and motion estimates.
    takeoff = next(obs.frame for obs in observations[2:] if "Space" in obs.held["keys"])
    overlap, clear = [], []
    for obs in observations:
        for seconds, jpeg in obs.frames:
            frame = round(seconds * obs.info["fps"])
            if frame < takeoff:
                continue
            with Image.open(BytesIO(jpeg)) as picture:
                pixels = picture.load()
                cap = [y for y in range(120, 305) for x in range(94, 128)
                       if pixels[x, y][0] < 110 and pixels[x, y][1] > 171 and pixels[x, y][2] > 130]
                stripe = [x for x in range(300) if any(
                    pixels[x, y][0] > 220 and pixels[x, y][1] < 170 and pixels[x, y][2] < 96
                    for y in range(278, 301))]
            # Include the dark outline on the barrier and the character's feet.
            if min(stripe) - 4 <= 133 and max(stripe) + 4 >= 90:
                overlap.append(frame)
            if max(cap) + 15 < 273:
                clear.append(frame - takeoff)
    assert clear and overlap and clear == list(range(min(clear), max(clear) + 1))
    return max(overlap) - max(clear), min(overlap) - min(clear)


class RunnerCamera(unittest.TestCase):
    def test_first_takeoff_on_both_cameras(self):
        minimum, maximum = proof_window(list(opening("proof")))
        for role in ("proof", "trial"):
            with self.subTest(role=role):
                player = agent.Agent()
                observations = list(opening(role))[:8]
                replies = [player.step(obs, tools(640, 400)) for obs in observations]
                self.assertEqual([act.tool for act in replies], ["press_key"] + ["skip"] * 6 + ["sequence"])
                self.assertEqual(replies[0].params, {"key": "Space"})
                reply, obs = replies[-1], observations[-1]
                sdk = Inputs(SimpleNamespace(viewport=(640, 400)))
                sdk.check_static(reply.tool, reply.params)
                steps = sdk.steps(reply.tool, reply.params)
                starts, end, _ = schedule(steps, obs.frame + obs.info["grid_frames"], set(), set())
                jump, = [start for step, start in zip(steps, starts, strict=True) if step["keys"] == ["Space"]]
                self.assertTrue(minimum <= jump <= maximum < end)
                self.assertFalse(steps[-1]["keys"])

    def test_caption_disappears_while_legend_persists(self):
        player = agent.Agent()
        waiting, pending, active = list(opening("proof"))[:3]
        for obs in (waiting, pending, active):
            self.assertTrue(agent.key_prompt(obs.image, "Space"))
            player.step(obs, tools(640, 400))
        self.assertIsNone(player.unfamiliar.entry)
        self.assertIsNotNone(player.unfamiliar.runner.previous_time)

    def test_keep_waiting_for_release_and_the_actual_prompt_to_leave(self):
        for condition in ("held", "refused", "unchanged caption"):
            with self.subTest(condition=condition):
                player = agent.Agent()
                waiting, pending, active = list(opening("trial"))[:3]
                if condition == "held":
                    active.held["keys"] = ["Space"]
                if condition == "refused":
                    pending.last_action["ok"] = False
                if condition == "unchanged caption":
                    picture = Image.open(BytesIO(waiting.image)).convert("RGB")
                    picture.paste(Image.open(BytesIO(active.image)).crop((0, 200, 640, 340)), (0, 200))
                    buf = BytesIO()
                    picture.save(buf, "JPEG", quality=95)
                    active.image = buf.getvalue()
                    active.frames = [(t, active.image) for t, _ in active.frames]
                    self.assertTrue(agent.key_prompt(active.image, "Space"))
                result = [player.step(obs, tools(640, 400)).tool for obs in (waiting, pending, active)]
                self.assertEqual(result, ["press_key", "skip", "skip"])
                self.assertIsNotNone(player.unfamiliar.entry)

    def test_track_edge_and_approach_in_either_direction(self):
        pictures = [agent.game_thumbnail(o.image, 384) for o in list(opening("proof"))[2:8]]
        floor, figures = agent.runner_objects(pictures[0])
        self.assertAlmostEqual(floor, 184, delta=1)
        self.assertEqual(len(figures), 2)
        for mirror in (False, True):
            for order, expected in ((pictures, ["sequence"]), (pictures[::-1], []), (pictures[:1] * 6, [])):
                runner = agent.Runner("Space")
                programs = []
                for turn, picture in enumerate(order, start=17):
                    if mirror:
                        picture = picture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    obs = Observation(frame=turn * 4, elapsed_s=turn / 5, image=b"",
                                      info=dict(fps=20, grid_frames=4))
                    tool, _ = runner.decide(picture, obs)
                    if tool != "skip":
                        programs.append(tool)
                self.assertEqual(programs, expected)

    def test_floating_silhouettes_do_not_define_a_floor(self):
        im = Image.new("RGB", (360, 220), "white")
        draw = ImageDraw.Draw(im)
        for x in range(0, 360, 24):
            draw.rectangle((x, 120 + x % 13, x + 23, 177), "#254060")
        draw.rectangle((0, 179, 359, 219), "#28262a")
        for x in (60, 160):
            draw.rectangle((x, 140, x + 16, 165), "#ffe018")
        floor, figures = agent.runner_objects(im)
        self.assertEqual(floor, 179)
        self.assertEqual(len(figures), 2)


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

    result = unittest.main(argv=["runner"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.skipped or result.testsRun != 5:
        sys.exit(1)
    pins = {"agent.py": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
