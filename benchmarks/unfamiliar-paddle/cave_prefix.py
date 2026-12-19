"""Replay the first Linux Cavebots decisions on the exact pictures seen by each run."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile


def pack(circuit, official, output):
    game = circuit / "games/cavebots"
    rows = [
        json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()
    ]
    assert len(rows) >= 18
    spec = json.loads((official / "games.json").read_bytes())["games"]["cavebots"]
    assert spec["published"]
    width, height = spec["viewport"]
    info = {k: spec[k] for k in ("controls", "description", "genre", "title")}
    info.update(game_id="cavebots", width=width, height=height, fps=20, grid_frames=4)
    sample = []
    with tarfile.open(output, "x:xz", preset=2) as archive:

        def add(name, data):
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            archive.addfile(entry, BytesIO(data))

        images = set()
        for row in rows[:18]:
            jpeg = (game / "opening" / f"{row['frame']:05}.jpg").read_bytes()
            digest = sha256(jpeg).hexdigest()
            assert digest == row["image_sha256"]
            if digest not in images:
                add(digest + ".jpg", jpeg)
                images.add(digest)
            sample.append(row)
        add("request.json", json.dumps({"info": info, "rows": sample}).encode())


def replay(runtime, official, archive):
    sys.path[:0] = [str(runtime), str(official)]
    from agent import Agent
    from gga.protocol import Observation, tools

    with tarfile.open(archive, "r:xz") as tape:
        packet = json.load(tape.extractfile("request.json"))
        assert len(packet["rows"]) == 18
        agent = Agent()
        info = packet["info"]
        catalog = tools(info["width"], info["height"])
        pointer = None
        previous = None
        for row in packet["rows"]:
            jpeg = tape.extractfile(row["image_sha256"] + ".jpg").read()
            assert sha256(jpeg).hexdigest() == row["image_sha256"]
            receipt = row["previous"]
            if previous and previous["tool"] in ("click", "move"):
                assert (
                    receipt.get("ok")
                    and not receipt.get("dropped")
                    and not receipt.get("replaced")
                )
                assert (
                    receipt["tool"] == previous["tool"]
                    and previous["frame"] < receipt["run_frame"] <= row["frame"]
                )
                pointer = [previous["params"][axis] for axis in ("x", "y")]
            obs = Observation(
                image=jpeg,
                elapsed_s=row["seconds"],
                frame=row["frame"],
                info=dict(info, remaining_s=30 - row["seconds"]),
                last_action=receipt,
                held={"pointer": pointer, "buttons": [], "keys": []},
            )
            decision = agent.step(obs, catalog)
            assert (decision.tool, decision.params) == (row["tool"], row["params"]), (
                row["frame"],
                decision,
                row,
            )
            previous = row
    return dict(
        served_notebook=json.loads((runtime / "listening.json").read_bytes())[
            "notebook_sha256"
        ],
        trace=archive.name,
        matching_actions=len(packet["rows"]),
        pointer_source="Coordinates of the preceding confirmed pointer command",
        last_frame=packet["rows"][-1]["frame"],
    )


def compare(parent, candidate, official):
    here = Path(__file__).resolve().parent
    identities = json.loads((here / "short-identity.json").read_bytes())
    results = {}
    for name in ("control", "trial", "short"):
        trace = here / "linux-openings" / (name + ".tar.xz")
        results[name] = {}
        for role, runtime in (("parent", parent), ("candidate", candidate)):
            output = subprocess.check_output(
                [sys.executable, __file__, "replay", runtime, official, trace]
            )
            row = json.loads(output)
            assert row["served_notebook"] == identities[role]
            results[name][role] = row
    return results


def verify_archived():
    from check_external import HERE, contents

    results = json.loads((HERE / "cave-prefixes.json").read_bytes())
    identities = json.loads((HERE / "short-identity.json").read_bytes())
    checked = {}
    for name in ("control", "trial", "short"):
        run = contents(HERE / "circuits" / ("linux-" + name + ".tar.xz"))
        path = HERE / "linux-openings" / (name + ".tar.xz")
        sample = contents(path)
        packet = json.loads(sample["request.json"])
        turns = run["games/cavebots/turns.jsonl"].splitlines()
        rows = [json.loads(line) for line in turns[:18]]
        assert rows == packet["rows"] and len(rows) == 18
        for row in rows:
            key = row["image_sha256"]
            assert sha256(sample[key + ".jpg"]).hexdigest() == key
        for role in ("parent", "candidate"):
            receipt = results[name][role]
            assert receipt["served_notebook"] == identities[role]
            assert receipt["matching_actions"] == 18
            assert receipt["last_frame"] == rows[-1]["frame"]
            assert receipt["trace"] == path.name
        checked[name] = len(rows)
    return checked


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for name, args in (
        ("pack", ("circuit", "official", "output")),
        ("replay", ("runtime", "official", "archive")),
        ("compare", ("parent", "candidate", "official")),
    ):
        sub = modes.add_parser(name)
        for arg in args:
            sub.add_argument(arg, type=Path)
    options = vars(parser.parse_args())
    mode = options.pop("mode")
    result = {"pack": pack, "replay": replay, "compare": compare}[mode](
        **{k: v.resolve() for k, v in options.items()}
    )
    if result:
        print(json.dumps(result, indent=2))
