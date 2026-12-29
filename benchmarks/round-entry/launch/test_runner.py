"""Exercise a shared start key and jumping over moving obstacles behind a railing."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image, ImageChops, ImageDraw, ImageFont


def packets(role="proof", count=8):
    folder = args.lab / "pairs" / ("runner-" + role)
    pictures = json.loads((folder / "pictures.json").read_bytes())
    requests = (folder / "camera-requests.jsonl").read_text().splitlines()

    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    observations = []
    for i in range(count):
        pic, request = pictures[i], json.loads(requests[i])
        assert pic["frame"] == request["frame"] == 4 * (i + 1) and not request["history"]
        frames = [(t, jpeg(key)) for t, key in pic["recent"]]
        assert frames[-1][1] == jpeg(pic["image"])
        observations.append(Observation(frame=pic["frame"], elapsed_s=pic["seconds"], frames=frames,
                                        image=frames[-1][1], held=pic["held"], **request["fields"]))
    return observations


def play(observations):
    player = agent.Agent()
    replies = [player.step(obs, tools(640, 400)) for obs in observations]
    return player.unfamiliar, replies


def caption(*, scale=1, offset=0, invert=False, erase=False, extra=None):
    obs, = packets("trial", 1)
    with Image.open(BytesIO(obs.image)) as source:
        image = source.convert("RGB")
    band = image.crop((170, 335, 470, 390))
    image.paste(image.getpixel((175, 336)), (170, 335, 470, 390))
    if erase:
        ImageDraw.Draw(band).rectangle((103, 0, 196, 55), fill=band.getpixel((2, 2)))
    if invert:
        band = ImageChops.invert(band)
    band = band.resize((round(band.width * scale), round(band.height * scale)))
    image.paste(band, (320 - band.width // 2, 335 + offset))
    if extra:
        draw = ImageDraw.Draw(image)
        draw.rectangle((175, 110, 475, 198), fill="#131f20")
        draw.text((320, 154), extra, anchor="mm", fill="white", font=ImageFont.load_default(size=28))
    stream = BytesIO()
    image.save(stream, "JPEG", quality=95)
    obs.image = stream.getvalue()
    obs.frames = [(t, obs.image) for t, _ in obs.frames]
    return obs


class SharedKey(unittest.TestCase):
    def test_verb_is_not_a_second_key(self):
        opening, = packets("trial", 1)
        self.assertEqual(opening.image, packets(count=1)[0].image)
        self.assertFalse(agent.key_prompt(opening.image, "Enter"))
        key, = agent.key_prompt(opening.image, "Space", positions=True)
        left, top, right, bottom = key
        self.assertTrue(left < .5 < right and top < .90 < bottom)
        game, (reply,) = play([opening])
        self.assertEqual((reply.tool, reply.params), ("press_key", {"key": "Space"}))
        self.assertTrue(game.entry.shared_jump)

    def test_relocated_scaled_and_inverted_captions(self):
        for options in (dict(scale=.8), dict(scale=1.25, offset=-180), dict(invert=True)):
            with self.subTest(**options):
                _, (reply,) = play([caption(**options)])
                self.assertEqual((reply.tool, reply.params), ("press_key", {"key": "Space"}))

    def test_competing_or_missing_key(self):
        for options in (dict(erase=True), dict(extra="Enter"), dict(extra="PRESS ENTER")):
            with self.subTest(**options):
                self.assertEqual(play([caption(**options)])[1][0].tool, "skip")

    def test_moving_or_stale_start(self):
        for failure in ("moving", "stale", "held"):
            with self.subTest(failure=failure):
                first, _, active = packets(count=3)
                if failure == "moving":
                    first.frames[0] = (first.frames[0][0], active.image)
                elif failure == "stale":
                    first.frames[-1] = first.frames[-2]
                else:
                    first.held["keys"] = ["Space"]
                self.assertEqual(play([first])[1][0].tool, "skip")

    def test_confirm_start_before_jump(self):
        for failure in ("denied", "late", "held", "pending", "unchanged"):
            with self.subTest(failure=failure):
                first, pending, active = packets(count=3)
                if failure == "denied":
                    pending.last_action["ok"] = False
                elif failure == "late":
                    pending.last_action["frame"] = first.frame
                elif failure == "held":
                    active.held["keys"] = ["Space"]
                elif failure == "pending":
                    active.program_left_s = .1
                else:
                    active.image = first.image
                    active.frames = [(t, first.image) for t, _ in active.frames]
                game, replies = play([first, pending, active])
                self.assertEqual([r.tool for r in replies], ["press_key", "skip", "skip"])
                self.assertIsNotNone(game.entry)

    def test_floor_below_rail_and_posts(self):
        for obs in packets(count=6)[2:]:
            floor, boxes = agent.runner_objects(agent.game_thumbnail(obs.image, 384))
            self.assertAlmostEqual(floor, 307 * 384 / 640, delta=1)
            self.assertEqual(len(boxes), 2)
            self.assertTrue(all(0 < floor - b <= 3 and r - l >= 20 for l, t, r, b in boxes))

    def test_tap_matches_control_and_releases(self):
        observations = packets()
        control = observations[-1].program[0]
        self.assertEqual(control["keys"], ["Space"])
        game, replies = play(observations[:-1])
        self.assertIsNone(game.entry)
        self.assertEqual([r.tool for r in replies], ["press_key"] + ["skip"] * 5 + ["sequence"])
        sdk = Inputs(SimpleNamespace(viewport=(640, 400)))
        action = replies[-1]
        sdk.check_static(action.tool, action.params)
        steps = sdk.steps(action.tool, action.params)
        starts, _, _ = schedule(steps, observations[-2].frame + 4, set(), set())
        jump, = [t for t, step in zip(starts, steps, strict=True) if step["keys"] == ["Space"]]
        self.assertAlmostEqual(jump, control["start_frame"], delta=1)
        self.assertEqual(starts[-1] - jump, control["end_frame"] - control["start_frame"])
        self.assertFalse(steps[-1]["keys"])

    def test_stale_or_pending_before_takeoff(self):
        for state in ("held", "pending", "missing", "stale"):
            with self.subTest(state=state):
                observations = packets(count=7)
                last = observations[-1]
                if state == "held":
                    last.held["keys"] = ["Space"]
                elif state == "pending":
                    last.program_left_s = .1
                elif state == "missing":
                    last.frames = []
                else:
                    last.frames[-1] = observations[-2].frames[-1]
                _, replies = play(observations)
                self.assertEqual([r.tool for r in replies], ["press_key"] + ["skip"] * 6)

    def test_mirrored_approaching_static_and_receding(self):
        observations = packets(count=7)[2:]
        images = [agent.game_thumbnail(obs.image, 384) for obs in observations]
        for mirror in (False, True):
            for sequence, expected in ((images, ["sequence"]), (images[::-1], []), (images[:1] * 5, [])):
                runner = agent.Runner("Space")
                actions = []
                for obs, image in zip(observations, sequence, strict=True):
                    if mirror:
                        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    action, _ = runner.decide(image, obs)
                    if action != "skip":
                        actions.append(action)
                self.assertEqual(actions, expected)

    def test_second_approach(self):
        runner = agent.Runner("Space")
        launches = []
        for obs in packets(count=19)[8:]:
            action, _ = runner.decide(agent.game_thumbnail(obs.image, 384), obs)
            if action == "sequence":
                launches.append(obs.frame)
        self.assertEqual(len(launches), 1)
        self.assertTrue(64 <= launches[0] <= 72)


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
    if not result.wasSuccessful() or result.testsRun != 10 or result.skipped:
        sys.exit(1)
    pins = {"agent.py": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
