"""Run the served notebooks again on original requests, then exchange the color channels."""

import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

from measure_trail import HERE, contents


def replay(runtime, official, archive):
    files = contents(archive)
    served = json.loads(files["served.json"])
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == served["agent"]
    assert (
        json.loads((runtime / "listening.json").read_bytes())["notebook_sha256"]
        == served["notebook"]
    )
    sys.path[:0] = [str(runtime), str(official)]
    from agent import Agent
    from gga.protocol import Observation, tools

    records = json.loads(files["pictures.json"])
    rows = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    info = records[0]["info"]
    player = Agent()
    recolored = None
    if "growing_trail" in served:
        assert (
            sha256((runtime / "growing_trail.py").read_bytes()).hexdigest()
            == served["growing_trail"]
        )
        recolored = Agent()

    @lru_cache(maxsize=256)
    def swapped(key):
        with Image.open(BytesIO(files["pictures/" + key + ".jpg"])) as im:
            red, green, blue = im.convert("RGB").split()
        buf = BytesIO()
        Image.merge("RGB", (blue, red, green)).save(buf, "PNG", compress_level=1)
        return buf.getvalue()

    catalog = tools(info["width"], info["height"])
    for packet, row in zip(records, rows, strict=True):
        for controller, changed in ((player, False), (recolored, True)):
            if controller is None:
                continue
            frames = [
                (t, swapped(key) if changed else files["pictures/" + key + ".jpg"])
                for t, key in packet["recent"]
            ]
            obs = Observation(
                image=frames[-1][1],
                elapsed_s=packet["seconds"],
                frame=packet["frame"],
                info=dict(info, remaining_s=round(60 - packet["seconds"], 5)),
                frames=frames,
                held=packet["held"],
                last_action=row["previous"],
            )
            reply = controller.step(obs, catalog)
            assert (reply.tool, reply.params) == (row["tool"], row["params"]), (
                packet["frame"],
                changed,
                reply,
                row,
            )
    return dict(
        notebook=served["notebook"],
        original=len(records),
        recolored=len(records) if recolored else 0,
    )


def compare(runs, official, early):
    result = {}
    labels = [
        "control-a",
        "control-b",
        "control-steer",
        "trial-a",
        "trial-b",
        "trial-steer",
    ]
    if early:
        labels.extend(
            ["control-fresh", "early-a", "early-b", "early-steer", "early-fresh"]
        )
    for name in labels:
        command = [
            sys.executable,
            __file__,
            "one",
            runs / name / "notebook",
            official,
            HERE / "games" / (name + ".tar.xz"),
        ]
        result[name] = json.loads(subprocess.check_output(command))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    one = sub.add_parser("one")
    for arg in ("runtime", "official", "archive"):
        one.add_argument(arg, type=lambda p: Path(p).resolve())
    all_runs = sub.add_parser("all")
    all_runs.add_argument("runs", type=lambda p: Path(p).resolve())
    all_runs.add_argument("official", type=lambda p: Path(p).resolve())
    all_runs.add_argument("--early", action="store_true")
    args = vars(parser.parse_args())
    function = replay if args.pop("mode") == "one" else compare
    print(json.dumps(function(**args), indent=2))
