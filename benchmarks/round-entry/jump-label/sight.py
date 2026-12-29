"""Recompute the key locations, measured motion and jump timing on six SDK requests."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from PIL import Image


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runners import AFFECTED, CANDIDATE, read, tour
from check_jump import load, check_jump


def original(benchmarks, scratch):
    study = benchmarks / "round-entry"
    source = study / AFFECTED / "rematch"
    prepare = run_path(str(study / "independent/prepare.py"))["runner"]
    prepare(benchmarks, study / "contrast-checks/build.json", scratch / "engine")
    schema = run_path(str(scratch / "engine/archive.py"))
    cameras = run_path(str(study / "rematches/cameras.py"))
    cards = cameras["cards"](source, "runner")
    assert cards["trial"]["score"] == 8 and cards["trial"]["events"][0]["request"] == 24
    tour.recordings.recorded(schema, source, "runner", cards, scratch)
    return scratch / "pairs/runner-trial"


def labels(obs, moving):
    import agent
    readings = []
    for stamp, jpeg in obs.frames[::3]:
        with Image.open(BytesIO(jpeg)) as image:
            keys = sorted(agent.key_prompt(jpeg, "Space", positions=True))
            positions = [[round(f * n) for f, n in zip(k, image.size * 2)] for k in keys]
            actions = [agent.jump_suffix(image, k, standalone=moving) for k in keys]
            readings.append(dict(frame=round(stamp * 20), jpeg=sha256(jpeg).hexdigest(),
                                 positions=positions, jump_words=actions))
    return readings


def track(observations):
    import agent
    from gga.protocol import validate
    player = agent.Agent()
    replies = []
    details = []
    signs = []
    released = None

    def log(frame, event, value):
        if event != "return":
            return
        if frame.f_code is agent.runner_scene.__code__:
            floor, boxes, _ = value
            image = frame.f_locals["image"]
            assert image.size == (384, 240) and len(boxes) == 2
            actor, obstacle = sorted(boxes)
            details.append(dict(frame=obs.frame, width=image.width, floor=floor, actor=actor,
                                obstacle=obstacle, gap=obstacle[0] - actor[2]))
        if frame.f_code is agent.Runner.decide.__code__ and "contact" in frame.f_locals:
            data = frame.f_locals
            details[-1].update(speed_px_s=round(data["self"].speed, 3),
                               contact_s=round(data["contact"], 5), lead_s=data["lead"],
                               wait_frames=data["wait"])

    for obs, tools in observations:
        sys.setprofile(log)
        try:
            action = player.step(obs, tools)
        finally:
            sys.setprofile(None)
        replies.append([action.tool, validate(action.tool, action.params, 640, 400)])
        if obs.frame == 4:
            assert player.unfamiliar.entry.repeated_jump == "jump"
            signs = labels(obs, False)
        if player.unfamiliar.entry is None and released is None:
            released = obs.frame
            signs += labels(obs, True)
    assert check_jump(dict(replies=replies, released=released))
    assert [row["frame"] for row in details] == [12, 16, 20, 24]
    assert [len(x["positions"]) for x in signs] == [2, 2, 1, 1]
    assert all(s["jump_words"][-1] == "jump" for s in signs)
    assert all(a["gap"] > b["gap"] for a, b in zip(details, details[1:]))
    program = replies[-1][1]["steps"]
    assert details[-1]["wait_frames"] == program[0]["duration_frames"]
    return dict(notebook=CANDIDATE, released=released, labels=signs, motion=details, decisions=replies)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "benchmarks"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    args = cli.parse_args()
    sys.path[:0] = [str(args.modules), str(args.kit)]
    build = read(args.modules.parent / "build.json")
    assert build["notebook"] == CANDIDATE
    for name, pin in build["files"].items():
        assert tour.digest(args.modules / name) == pin
    with TemporaryDirectory() as tmp:
        folder = original(args.benchmarks, Path(tmp))
        print(json.dumps(track(load(args.benchmarks, folder)), indent=2))
