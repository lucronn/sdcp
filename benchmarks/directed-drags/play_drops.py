"""Record matched 30-second organizer runs and judge only after play.

play_drops.py play RUNS BENCHMARKS NOTEBOOK OUTPUT
play_drops.py compare CONTROL_OUTPUT CANDIDATE_OUTPUT

Use the practice_notebook.py environment and new directories for every run.
"""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
from shutil import copyfile, copytree, ignore_patterns
import subprocess
import sys

from PIL import Image


CONTROL = "fc1ad2a73c39245754a0a3fb077f8af9857a918a3a76c5971fedf20bc90e0cec"
DATE = "2026-12-28"
SALT = "drops1"
SECONDS = 30
VIEWPORT = [640, 400]
GAME = {
    "entry": "drop/index.html",
    "title": "Ball placement",
    "genre": "puzzle",
    "published": False,
    "description": "Drag the red ball onto the blue square.",
    "controls": "Use the left mouse button to drag and drop.",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x") as output:
        print(json.dumps(value, indent=2), file=output)


def pins(folder):
    return {str(p.relative_to(folder)): digest(p) for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def play(runs, benchmarks, notebook, output):
    public = runs / "bar-redraw-20261227"
    project = public / "trial/installed"
    recorder = benchmarks / "unfamiliar-paddle/play.py"
    output.mkdir(parents=True)
    kit = output / "kit"
    copytree(public / "rebuilt/selected/kit", kit,
             ignore=ignore_patterns("assets", "games.json", "__pycache__", ".git"))
    asset = kit / "assets" / GAME["entry"]
    asset.parent.mkdir(parents=True)
    copyfile(Path(__file__).with_name("drop.html"), asset)
    write(kit / "games.json", {
        "default_minutes": 1, "default_viewport": VIEWPORT, "games": {"drop": GAME},
    })
    write(output / "inputs.json", {
        "notebook": digest(notebook),
        "recorder": digest(recorder),
        "practice": digest(project / "practice_notebook.py"),
        "kit": pins(kit),
        "date": DATE,
        "seed_salt": SALT,
        "seconds": SECONDS,
    })
    with (output / "game.log").open("x") as log:
        subprocess.run([
            sys.executable, "-B", recorder, project, kit, notebook, output / "game", "drop",
            "--minutes", str(SECONDS / 60), "--day", DATE, "--seed-salt", SALT,
        ], check=True, stdout=log, stderr=subprocess.STDOUT)
    print(output, read(output / "game/practice.json")["steps"], "decisions")


def confirmed(before, after):
    receipt = after["previous"]
    return (
        receipt.get("tool") == before["tool"]
        and receipt.get("frame") == after["frame"]
        and receipt.get("ok") is True
        and not any(receipt.get(k) for k in ("error", "replaced", "dropped", "notice"))
    )


def lamps(image):
    lit = [min(image.getpixel((180 + i * 40, 32))) > 220 for i in range(8)]
    if lit != sorted(lit, reverse=True):
        raise ValueError("Unreadable progress lights")
    return sum(lit)


def red(image, point):
    r, g, b = image.getpixel(point)
    return r > 180 and max(g, b) < 100


def check_drop(turns, index, lights):
    """Require a witnessed hold, uninterrupted program, button up and two settled pictures."""
    command = turns[index]
    params = command["params"]
    source = [params["x"], params["y"]]
    target = [params["x2"], params["y2"]]
    result = {"request": command["frame"], "source": source, "target": target, "verified": False}
    tail = turns[index + 1:]
    if not tail or not confirmed(command, tail[0]):
        return result
    start = tail[0]
    program = start["program"]
    if len(program) < 3 or program[-1]["buttons"] or start["held"]["pointer"] != source:
        return result
    release = program[-1]["start_frame"]
    result["scheduled_up"] = release
    released = next((row for row in tail if "left" not in row["held"]["buttons"]), None)
    if not released:
        return result
    result["observed_up"] = released["frame"]
    level = command["lamps"]
    first_lit = next((frame for frame in range(command["frame"] + 1, release + 2)
                      if lights.get(frame) == level + 1), None)
    result["first_lit"] = first_lit
    result["early_release"] = released["frame"] < release or (first_lit is not None and first_lit < release)
    moving = [row for row in tail if row["frame"] < release]
    if (
        not moving or first_lit is None or any(row["tool"] != "skip" for row in moving)
        or result["early_release"] or released["held"]["pointer"] != target
        or [program[-2]["x"], program[-2]["y"]] != target
        or not all(confirmed(a, b) for a, b in pairwise([command, *moving, released]))
    ):
        return result
    with Image.open(command["picture"]) as image:
        r, g, b = image.getpixel(target)
        if not red(image, source) or not (b > 180 and max(r, g) < 140):
            return result
    # A redraw can already show the lamp on the release frame. Require two
    # further settled observations strictly after the scheduled release.
    settled = [row for row in tail if row["frame"] > release][:2]
    if len(settled) != 2 or settled[-1]["frame"] > release + 8:
        return result
    for row in settled:
        with Image.open(row["picture"]) as image:
            if (row["lamps"] != level + 1 or not red(image, target)
                    or red(image, source) or row["held"]["buttons"]):
                return result
    result.update(verified=True, placed=settled[0]["lamps"], frames=[row["frame"] for row in settled],
                  pictures=[row["image_sha256"] for row in settled])
    return result


def measure(folder, inputs):
    game = folder / "game"
    practice = read(game / "practice.json")
    detail, = read(game / "gga_run_details.json")["per_game_results"]
    render = detail["render_stats"]
    cadence = detail["cadence_stats"]
    turns = list(map(json.loads, (game / "turns.jsonl").read_bytes().splitlines()))
    requests = list(map(json.loads, (game / "camera-requests.jsonl").read_bytes().splitlines()))
    pictures = read(game / "pictures.json")
    info = pictures[0]["info"]
    if not (
        inputs["kit"] == pins(folder / "kit")
        and digest(Path(__file__).with_name("drop.html")) == inputs["kit"]["assets/drop/index.html"]
        and inputs["notebook"] == practice["notebook_sha256"]
        and inputs["date"] == practice["practice_date"] == DATE
        and inputs["seed_salt"] == practice["practice_seed_salt"] == SALT
        and inputs["seconds"] == practice["game_s"] == detail["elapsed_s"] == SECONDS
        and practice["seed"] == detail["seed"]
        and practice["game"] == detail["game_id"] == "drop"
        and len(turns) == practice["steps"] == detail["steps"] == cadence["replies"]
        and [info["width"], info["height"]] == VIEWPORT
        and info["description"] == GAME["description"] and info["controls"] == GAME["controls"]
        and detail["status"] == "ok" and render["headless"]
    ):
        raise ValueError(f"Inconsistent recording in {folder}")
    lights = {}
    readings = {}
    for row, shot, request in zip(turns, pictures, requests, strict=True):
        if not (
            row["frame"] == shot["frame"] == request["frame"]
            and row["image_sha256"] == shot["image"] == shot["recent"][-1][1]
            and row["previous"] == request["fields"]["last_action"]
        ):
            raise ValueError(f"Mismatched camera at frame {row['frame']}")
        for seconds, key in shot["recent"]:
            if key not in readings:
                path = game / "pictures" / (key + ".jpg")
                if digest(path) != key:
                    raise ValueError(f"Changed camera image {key}")
                with Image.open(path) as image:
                    readings[key] = lamps(image)
            lights[round(seconds * 20)] = readings[key]
        row.update(picture=game / "pictures" / (shot["image"] + ".jpg"),
                   lamps=readings[shot["image"]], held=shot["held"], program=request["fields"]["program"])
    overlapping = [row for row in turns if row["held"]["buttons"] or
                   any(step["buttons"] for step in row["program"])]
    skips = sum(row["tool"] == "skip" for row in overlapping)
    drops = [check_drop(turns, i, lights) for i, row in enumerate(turns) if row["tool"] == "drag"]
    verified = [d["placed"] for d in drops if d["verified"]]
    failures = {key: practice[key] for key in ("agent_errors", "refused", "dropped")}
    failures.update(
        replacements=cadence["replaced"], timeouts=render["input_timeouts"],
        early_releases=sum(bool(d.get("early_release")) for d in drops),
        unconfirmed=sum(not confirmed(a, b) for a, b in pairwise(turns)),
        interruptions=len(overlapping) - skips, unverified_drags=len(drops) - len(verified),
        inconsistent_lamps=verified != list(range(1, turns[-1]["lamps"] + 1)),
        incomplete_grid=[row["frame"] for row in turns] != list(range(4, SECONDS * 20, 4)),
        missing_pictures=sorted(lights) != list(range(1, turns[-1]["frame"] + 1)),
    )
    return {
        "notebook": inputs["notebook"], "inputs_sha256": digest(folder / "inputs.json"),
        "browser": render["browser"], "seed": practice["seed"], "seconds": practice["game_s"],
        "first_picture": pictures[0]["image"], "steps": len(turns), "receipts": len(turns) - 1,
        "actions": dict(Counter(row["tool"] for row in turns)), "moving_decisions": len(overlapping),
        "moving_skips": skips, "verified": len(verified), "drops": drops, "failures": failures,
        "evidence": {name: digest(game / name) for name in (
            "pictures.json", "camera-requests.jsonl", "turns.jsonl", "practice.json", "gga_run_details.json"
        )},
    }


def compare(control, candidate):
    old_inputs, new_inputs = [read(folder / "inputs.json") for folder in (control, candidate)]
    if (old_inputs["notebook"] != CONTROL or new_inputs["notebook"] == CONTROL
            or old_inputs != {**new_inputs, "notebook": CONTROL}):
        raise ValueError("Expected the pinned control and a distinct candidate with matching fixture inputs")
    old = measure(control, old_inputs)
    new = measure(candidate, new_inputs)
    if any(old[key] != new[key] for key in ("browser", "seed", "seconds", "first_picture")):
        raise ValueError("Different browser, seed, duration or opening picture")
    clean = all(not any(run["failures"].values()) for run in (old, new))
    passed = clean and new["verified"] >= 3 and new["verified"] > old["verified"]
    report = candidate / "comparison.json"
    results = {"control": old, "candidate": new, "passed": passed}
    if report.exists():
        if read(report) != results:
            raise ValueError("The saved comparison differs from the recordings")
    else:
        write(report, results)
    for run in (old, new):
        print(run["notebook"], run["verified"], "placements", run["actions"], run["failures"])
    if not passed:
        raise SystemExit("Placement comparison missed a threshold")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    record = commands.add_parser("play")
    for arg in ("runs", "benchmarks", "notebook", "output"):
        record.add_argument(arg, type=Path)
    record.set_defaults(run=play)
    score = commands.add_parser("compare")
    score.add_argument("control", type=Path)
    score.add_argument("candidate", type=Path)
    score.set_defaults(run=compare)
    args = vars(parser.parse_args())
    run = args.pop("run")
    run(**{k: v.resolve() for k, v in args.items()})


if __name__ == "__main__":
    main()
