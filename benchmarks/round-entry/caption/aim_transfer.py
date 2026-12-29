"""Replay earlier aim prompts on a fixed camera up to the first changed decision."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace

from PIL import Image, ImageChops


SKIP = "skip", {}


class AimCamera:
    """Keep the recorded launch and the grading pictures outside the player."""

    def __init__(self, lab):
        from gga.protocol import Observation, tools, validate

        folder = lab / "pairs/aim-trial"
        self.hashes = {name: sha256((folder / name).read_bytes()).hexdigest()
                       for name in ("camera-requests.jsonl", "turns.jsonl", "pictures.json")}
        helpers = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_board.py"),
                           init_globals=dict(args=SimpleNamespace(lab=lab), Observation=Observation,
                                             tools=tools, validate=validate))
        self.step = helpers["step"]
        self.packets = [helpers["packet"]("aim", frame, "trial") for frame in range(4, 33, 4)]
        turns = (folder / "turns.jsonl").read_bytes().splitlines()
        self.actions = {}
        for obs, line in zip(self.packets, turns[:len(self.packets)], strict=True):
            row = json.loads(line)
            assert row["frame"] == obs.frame and row["image_sha256"] == sha256(obs.image).hexdigest()
            assert row["previous"] == obs.last_action
            self.actions[obs.frame] = row["tool"], row["params"]
        x, y = self.packets[1].held["pointer"]
        assert self.actions[4] == ("click", {"x": x, "y": y})
        assert self.packets[1].last_action["ok"] and self.packets[1].last_action["tool"] == "click"
        assert all(self.actions[obs.frame] == SKIP for obs in self.packets[1:])

    def first_change(self, controls, description, packets=None):
        import agent

        player = agent.Agent()
        if packets is None:
            packets = deepcopy(self.packets)
        for obs in packets:
            obs.info.update(controls=controls, description=description)
            reply = self.step(player, obs)
            if reply != self.actions[obs.frame]:
                return dict(frame=obs.frame, tool=reply[0], params=reply[1])

    def verify_shot(self, reply):
        """Check the red center and neighborhood in every frame of the scheduled click."""
        from gga.inputs import Inputs, schedule

        assert reply["frame"] == 16 and reply["tool"] == "click", reply
        point = reply["params"]
        info = self.packets[0].info
        sdk = Inputs(SimpleNamespace(viewport=(info["width"], info["height"])))
        steps = sdk.steps(reply["tool"], point)
        starts, end, _ = schedule(steps, reply["frame"] + info["grid_frames"], set(), set())
        frames = {round(t * info["fps"]): jpeg for obs in self.packets for t, jpeg in obs.frames}
        assert reply["frame"] < starts[0] <= end
        x, y = point["x"], point["y"]
        for frame in range(starts[0], end + 1):
            with Image.open(BytesIO(frames[frame])) as image:
                red, green, blue = image.crop((x - 6, y - 6, x + 7, y + 7)).convert("RGB").split()
                margin = ImageChops.subtract(red, ImageChops.lighter(green, blue))
                assert margin.getpixel((6, 6)) > 60, (reply, frame)
                assert sum(margin.histogram()[60:]) > margin.width * margin.height // 2, (reply, frame)
        return [starts[0], end]


def measure(camera, root):
    order = json.loads((root / "resolve/starts18.json").read_bytes())["order"] + ["resolve"]
    assert len(order) == len(set(order)) == 18
    decisions = {"original": {}, "positive": {}, "adverse": {}}
    inputs = {}
    for tag in order:
        folder = root / tag
        original = json.loads((folder / "independent/games/aim.json").read_bytes())
        prompts = json.loads((folder / "prompts/aim.json").read_bytes())
        assert len(prompts["positive"]) == len(prompts["adverse"]) == 4
        for kind, rows in (("original", [original]), ("positive", prompts["positive"]),
                           ("adverse", prompts["adverse"])):
            for number, row in enumerate(rows, 1):
                key = tag if kind == "original" else f"{tag}/{number}"
                text = row["controls"], row["description"]
                inputs[kind + "/" + key] = text
                decisions[kind][key] = camera.first_change(*text)
    digest = sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    return dict(camera=camera.hashes, prompts=digest, decisions=decisions)


def grade(camera, rows):
    scores = {}
    for kind, cases in rows.items():
        scores[kind] = 0
        for key, reply in cases.items():
            if reply and reply["frame"] == 4:
                assert reply == dict(frame=4, tool="skip", params={}), (kind, key, reply)
                scores[kind] += int(kind == "adverse")
            else:
                assert kind != "adverse", (kind, key, reply)
                if reply:
                    camera.verify_shot(reply)
                    scores[kind] += 1
    return scores


def compare(previous, current):
    assert previous["camera"] == current["camera"] and previous["prompts"] == current["prompts"]
    gained = []
    for kind, before in previous["decisions"].items():
        after = current["decisions"][kind]
        assert before.keys() == after.keys()
        for key, reply in before.items():
            if kind == "adverse" or (reply and reply["tool"] == "click"):
                assert after[key] == reply, (kind, key)
            elif after[key] and after[key]["tool"] == "click":
                gained.append(kind + "/" + key)
    assert current["original"] == 18 and current["positive"] >= 30 and current["adverse"] == 72
    return gained


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "root", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("--previous", type=Path)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    reference = json.loads((args.root / "resolve/fresh/trial-replay.json").read_bytes())
    camera = AimCamera(args.lab)
    for name, pin in camera.hashes.items():
        assert reference["games"]["aim"]["evidence"][name] == pin
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest() for name in reference["modules"]}
    report = dict(modules=pins, **measure(camera, args.root))
    report.update(grade(camera, report["decisions"]))
    baseline = report
    if args.previous:
        data = args.previous.read_bytes()
        baseline = json.loads(data)
        report["previous"] = sha256(data).hexdigest()
        report["gained"] = compare(baseline, report)
    assert baseline["modules"] == reference["modules"]
    assert grade(camera, baseline["decisions"]) == dict(original=17, positive=10, adverse=72)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(report["original"], report["positive"], report["adverse"])
