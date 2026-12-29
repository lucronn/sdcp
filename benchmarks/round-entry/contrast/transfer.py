"""Measure grid recognition and delivery transfer from the first 15 camera sets."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from math import dist
from pathlib import Path
from runpy import run_path
import sys
import tarfile

import numpy as np
from PIL import Image


ROUNDS = (".", "followup", "scope", "roles", "meaning", "confidence", "transfer", "readout",
          "visible", "recovery", "bindings", "launch", "crossed", "continue", "ground")
START = "press_key", {"key": "Space"}
SKIP = "skip", {}


def digest(data):
    return sha256(data).hexdigest()


def load_game(folder, name, proofs, results):
    labels = ["proof", "trial"]
    if name == "drag":
        labels += ["ranked", "reference"]
    recordings = {}
    with tarfile.open(folder / "cameras" / (name + ".tar.xz"), "r|xz") as archive:
        for member in archive:
            if member.isfile() and member.name.startswith("pairs/"):
                _, pair, file = member.name.split("/", 2)
                label = pair.removeprefix(name + "-")
                if label in labels and (file.endswith(".jpg") or file in
                                        ("turns.jsonl", "pictures.json", "camera-requests.jsonl")):
                    recordings.setdefault(label, {})[file] = archive.extractfile(member).read()
    for role in labels:
        record = recordings[role]
        card = proofs[name] if role == "proof" else results[name]["players"][role]
        for file in ("turns.jsonl", "pictures.json", "camera-requests.jsonl"):
            assert digest(record[file]) == card["evidence"][file]
        record["turns"] = [json.loads(line) for line in record["turns.jsonl"].splitlines()]
    return recordings


def jpeg(record, key):
    raw = record["pictures/" + key + ".jpg"]
    assert digest(raw) == key
    return raw


def sample_grid(recordings, name):
    proof = recordings["proof"]
    steps = proof["turns"]
    if name == "field":
        active = next(r for r in steps if r["tool"] == "click")
    else:
        active = next((r for r in steps[1:] if r["tool"] != "skip"), steps[-1])
    trial = recordings["trial"]
    assert steps[0]["frame"] == 4 and trial["turns"][-1]["frame"] == 596
    grids = []
    for record, row in ((proof, steps[0]), (proof, active), (trial, trial["turns"][-1])):
        with Image.open(BytesIO(jpeg(record, row["image_sha256"]))) as image:
            grid = minefield.opening_grid(np.asarray(image.convert("L"), dtype=np.int16))
        grids.append(None if grid is None else [list(grid.xs), list(grid.ys), grid.separated])
    return grids


def delivery(recordings, tag, instructions, packets, endpoints):
    for role in ("trial", "ranked", "reference"):
        record = recordings[role]
        asks = [json.loads(line) for line in record["camera-requests.jsonl"].splitlines()[:3]]
        info = asks[0]["fields"]["info"]
        brief = info["description"], info["controls"]
        assert instructions.setdefault(tag, brief) == brief
        steps = record["turns"]
        if [(r["tool"], r["params"]) for r in steps[:2]] != [START, SKIP]:
            continue
        pictures = json.loads(record["pictures.json"])
        stream = []
        for i, request in enumerate(asks):
            pic = pictures[i]
            assert request["frame"] == pic["frame"] == steps[i]["frame"] == 4 * (i + 1)
            assert not request["history"]
            recent = [(t, jpeg(record, key)) for t, key in pic["recent"]]
            assert recent[-1][1] == jpeg(record, pic["image"]) == jpeg(record, steps[i]["image_sha256"])
            stream.append(Observation(frame=pic["frame"], elapsed_s=pic["seconds"], frames=recent,
                                      image=recent[-1][1], held=pic["held"], **request["fields"]))
        assert stream[1].last_action["ok"] and not stream[-1].held["keys"]
        packets[tag] = stream
        control = next(row for row in recordings["proof"]["turns"] if row["tool"] == "drag")
        endpoints[tag] = control["params"]
        break


def held(first, mid, active):
    active.held["keys"] = ["Space"]


def rejected(first, mid, active):
    mid.last_action["ok"] = False


def matrix(root, packets, instructions, endpoints):
    replay = run_path(str(root / "ground/test_drag.py"),
                      init_globals=dict(packets=packets, agent=agent, tools=tools))
    decide = replay["decide"]
    assert len(instructions) == 15 and len(packets) == 6
    rows = {}
    adverse = [(held, ""), (rejected, ""), (None, " Do not drag until instructed."),
               (None, " Each blue square placed on a red ball wins one point.")]
    for scene in packets:
        expected = endpoints[scene]
        for name, (goal, controls) in instructions.items():
            frame, (tool, params) = decide(scene, goal, controls)
            assert tool in ("skip", "drag")
            if tool == "drag":
                assert frame == 12
                for keys in (("x", "y"), ("x2", "y2")):
                    assert dist([params[k] for k in keys], [expected[k] for k in keys]) <= 2
            for fault, clause in adverse:
                assert decide(scene, goal + clause, controls, fault)[1] == SKIP, (scene, name, clause)
            rows[scene + "/" + name] = dict(frame=frame, tool=tool, params=params)
    return rows


def measure(root):
    instructions, packets, endpoints, grids = {}, {}, {}, {}
    for tag in ROUNDS:
        folder = root / tag / "fresh"
        plan = (folder / "registration.json").read_bytes()
        results = json.loads((folder / "results.json").read_bytes())
        controls = (folder / "controls.json").read_bytes()
        assert digest(plan) == results["registration"] and digest(controls) == json.loads(plan)["controls"]
        proofs = json.loads(controls)["observations"]
        assert len(proofs) == 6
        for name in sorted(proofs):
            recordings = load_game(folder, name, proofs, results["games"])
            grids[tag + "/" + name] = sample_grid(recordings, name)
            if name == "drag":
                delivery(recordings, tag, instructions, packets, endpoints)
    rows = matrix(root, packets, instructions, endpoints)
    return dict(grids=grids, matched=sum(r["tool"] == "drag" for r in rows.values()), deliveries=rows,
                adverse=len(rows) * 4, covered=sum(grids[tag + "/field"][1] is not None for tag in ROUNDS))


def compare(old, new):
    assert old["matched"] == 57 and old["covered"] == 14 and old["adverse"] == new["adverse"] == 360
    assert new["covered"] == 15
    for name, triple in old["grids"].items():
        for a, b in zip(triple, new["grids"][name], strict=True):
            if a is not None or not name.endswith("/field"):
                assert a == b, name
    gained = set()
    for key, before in old["deliveries"].items():
        after = new["deliveries"][key]
        if before["tool"] == "drag":
            assert after == before, key
        elif after["tool"] == "drag":
            gained.add(key.split("/")[1])
    assert len(gained) >= 2 and new["matched"] > old["matched"]
    return sorted(gained)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "root", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    cli.add_argument("--previous", type=Path)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import minefield
    from gga.protocol import Observation, tools

    build = json.loads((args.modules.parent / "build.json").read_bytes())
    for name, pin in build["files"].items():
        assert digest((args.modules / name).read_bytes()) == pin
    report = dict(notebook=build["notebook"], **measure(args.root))
    if args.previous:
        report["gained"] = compare(json.loads(args.previous.read_bytes()), report)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(report["matched"], report["covered"], report["adverse"])
