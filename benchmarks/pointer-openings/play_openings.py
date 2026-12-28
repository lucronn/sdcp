"""Record two 30-second offline games and judge their matched cameras after play."""

import argparse
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from itertools import pairwise
import json
from math import dist
from pathlib import Path
from shutil import copyfile, copytree, ignore_patterns
import subprocess
import sys

from PIL import Image, ImageChops


CONTROL = "eba4cb099b2a1ea799c1dcadd7e5bb0d85afdc02ffa4ce3ec7f5f5e87bd933f8"
GAMES = {
    "drop": {
        "entry": "drop/index.html", "title": "Ball placement", "genre": "puzzle",
        "published": False, "description": "Drag the red ball onto the blue square.",
        "controls": "Press Space to start. Use the left mouse button to drag and drop.",
    },
    "aim": {
        "entry": "aim/index.html", "title": "Moving targets", "genre": "arcade",
        "published": False, "description": "Hit the moving red targets.",
        "controls": "Click to start. Left click to shoot.",
    },
}


def load_referee(benchmarks):
    path = benchmarks / "directed-drags/play_drops.py"
    spec = spec_from_file_location("play_drops", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture(name):
    return Path(__file__).with_name(name + ".html")


def play(args, ref):
    public = args.runs / "bar-redraw-20261227"
    project = public / "trial/installed"
    recorder = args.benchmarks / "unfamiliar-paddle/play.py"
    output = args.output
    output.mkdir(parents=True)
    kit = output / "kit"
    copytree(public / "rebuilt/selected/kit", kit,
             ignore=ignore_patterns("assets", "games.json", "__pycache__", ".git"))
    game = GAMES[args.name]
    asset = kit / "assets" / game["entry"]
    asset.parent.mkdir(parents=True)
    copyfile(fixture(args.name), asset)
    ref.write(kit / "games.json", {
        "default_minutes": 1, "default_viewport": ref.VIEWPORT, "games": {args.name: game},
    })
    ref.write(output / "inputs.json", {
        "notebook": ref.digest(args.notebook), "recorder": ref.digest(recorder),
        "practice": ref.digest(project / "practice_notebook.py"), "kit": ref.pins(kit),
        "date": ref.DATE, "seed_salt": ref.SALT, "seconds": ref.SECONDS,
    })
    with (output / "game.log").open("x") as log:
        subprocess.run([
            sys.executable, "-B", recorder, project, kit, args.notebook, output / "game", args.name,
            "--minutes", str(ref.SECONDS / 60), "--day", ref.DATE, "--seed-salt", ref.SALT,
        ], check=True, stdout=log, stderr=subprocess.STDOUT)
    print(output, ref.read(output / "game/practice.json")["steps"], "decisions")


def aim_lamps(image):
    """Read the settled prefix of the lane indicators. A white light is a hit."""
    marks = []
    for i in range(14):
        r, g, b = image.getpixel((60 + i * 40, 32))
        if min(r, g, b) > 220:
            marks.append("H")
        elif r > 200 and g > 150 and b < 120:
            marks.append("M")
        elif max(r, g, b) < 130:
            marks.append(".")
        else:
            raise ValueError("Unreadable aim indicator")
    result = "".join(marks).rstrip(".")
    if "." in result:
        raise ValueError("Nonconsecutive lane results")
    return result


def aim_center(image):
    red, green, blue = image.split()
    excess = ImageChops.subtract(red, ImageChops.lighter(green, blue))
    box = excess.point([0] * 110 + [255] * 146).getbbox()
    if box is None:
        return None
    left, top, right, bottom = box
    if not (26 <= right - left <= 36 and 26 <= bottom - top <= 36):
        raise ValueError(f"Unclear red target at {box}")
    return [round((left + right) / 2), round((top + bottom) / 2)]


def read_frame(ref, name, path, key):
    if ref.digest(path) != key:
        raise ValueError(f"Changed camera image {key}")
    with Image.open(path) as image:
        if list(image.size) != ref.VIEWPORT:
            raise ValueError("Wrong image size")
        title = image.getpixel((8, 8))[1] > 70
        if name == "drop":
            return {"key": key, "title": title, "lamps": ref.lamps(image)}
        marks = aim_lamps(image)
        return {"key": key, "title": title, "marks": marks, "lamps": marks.count("H"),
                "target": aim_center(image)}


def read_camera(ref, name, game, turns):
    pictures = ref.read(game / "pictures.json")
    requests = map(json.loads, (game / "camera-requests.jsonl").read_bytes().splitlines())
    frames = {}
    readings = {}
    for row, shot, request in zip(turns, pictures, requests, strict=True):
        fields = request["fields"]
        info = fields["info"]
        if not (
            row["frame"] == shot["frame"] == request["frame"]
            and row["image_sha256"] == shot["image"] == shot["recent"][-1][1]
            and row["previous"] == fields["last_action"]
            and [info["width"], info["height"]] == ref.VIEWPORT
            and info["fps"] == 20 and info["grid_frames"] == 4
            and all(info[k] == GAMES[name][k] for k in ("description", "controls"))
            and [round(t * 20) for t, _ in shot["recent"]] == list(range(row["frame"] - 3, row["frame"] + 1))
        ):
            raise ValueError(f"Mismatched camera at frame {row['frame']}")
        for seconds, key in shot["recent"]:
            path = game / "pictures" / (key + ".jpg")
            if key not in readings:
                readings[key] = read_frame(ref, name, path, key)
            frames[round(seconds * 20)] = readings[key]
        row.update(picture=game / "pictures" / (shot["image"] + ".jpg"),
                   lamps=readings[shot["image"]]["lamps"], held=shot["held"], program=fields["program"])
    return frames


def opening(ref, name, turns, frames):
    index = next((i for i, row in enumerate(turns) if row["tool"] != "skip"), None)
    if index is None or index + 1 >= len(turns):
        return index, {"verified": False}
    command, receipt = turns[index:index + 2]
    params = command["params"]
    if name == "drop":
        valid = command["tool"] == "press_key" and params.get("key") == "Space"
    else:
        valid = (command["tool"] == "click" and params.get("button", "left") == "left"
                 and dist([params["x"], params["y"]], [320, 212]) <= 68)
    applied = receipt["frame"]
    changed = next((f for f, image in frames.items() if not image["title"]), None)
    verified = (
        valid and ref.confirmed(command, receipt) and changed in (applied, applied + 1)
        and all(image["title"] == (f < changed) for f, image in frames.items())
        and frames[changed]["lamps"] == 0
    )
    return index, {"verified": verified, "request": command["frame"], "tool": command["tool"],
                   "params": params, "applied": applied, "first_play_frame": changed,
                   "first_play_picture": frames[changed]["key"] if changed else None}


def check_shot(ref, turns, index, frames):
    command = turns[index]
    f = command["frame"]
    params = command["params"]
    point = [params["x"], params["y"]]
    result = {"request": f, "point": point, "target": frames[f]["target"], "verified": False}
    if index + 1 >= len(turns):
        return result
    reply = turns[index + 1]
    applied = reply["frame"]
    if applied + 2 not in frames:
        return result
    # The organizer can photograph a redraw on the application frame or the next one.
    before = frames[applied - 1]
    expected = frames[f]["marks"] + "H"
    first_lit = next((i for i in (applied, applied + 1) if frames[i]["marks"] == expected), None)
    result.update(applied=applied, first_lit=first_lit, last_center=before["target"])
    if (not ref.confirmed(command, reply) or params.get("button", "left") != "left"
            or reply["held"]["pointer"] != point or first_lit is None
            or not frames[f]["target"] or not before["target"]
            or before["marks"] != frames[f]["marks"]
            or before["target"] == frames[f]["target"]
            or frames[applied + 2]["marks"] != expected or frames[applied + 2]["target"]):
        return result
    result.update(verified=True, lane=len(expected), picture=frames[first_lit]["key"])
    return result


def measure(ref, name, folder, inputs):
    game = folder / "game"
    practice = ref.read(game / "practice.json")
    detail, = ref.read(game / "gga_run_details.json")["per_game_results"]
    render = detail["render_stats"]
    cadence = detail["cadence_stats"]
    turns = list(map(json.loads, (game / "turns.jsonl").read_bytes().splitlines()))
    if not (
        inputs["kit"] == ref.pins(folder / "kit")
        and ref.digest(fixture(name)) == inputs["kit"][f"assets/{name}/index.html"]
        and inputs["notebook"] == practice["notebook_sha256"]
        and inputs["date"] == practice["practice_date"] == ref.DATE
        and inputs["seed_salt"] == practice["practice_seed_salt"] == ref.SALT
        and inputs["seconds"] == practice["game_s"] == detail["elapsed_s"] == ref.SECONDS
        and practice["seed"] == detail["seed"] and practice["game"] == detail["game_id"] == name
        and len(turns) == practice["steps"] == detail["steps"] == cadence["replies"]
        and detail["status"] == "ok" and render["headless"]
    ):
        raise ValueError(f"Inconsistent recording in {folder}")
    frames = read_camera(ref, name, game, turns)
    first, start = opening(ref, name, turns, frames)
    failures = {key: practice[key] for key in ("agent_errors", "refused", "dropped")}
    intended = "drag" if name == "drop" else "click"
    failures.update(
        replacements=cadence["replaced"], timeouts=render["input_timeouts"],
        unconfirmed=sum(not ref.confirmed(a, b) for a, b in pairwise(turns)),
        incomplete_grid=[row["frame"] for row in turns] != list(range(4, ref.SECONDS * 20, 4)),
        missing_pictures=sorted(frames) != list(range(1, ref.SECONDS * 20 - 3)),
        opening_failed=not start["verified"],
        unexpected=sum(i != first and row["tool"] not in ("skip", intended) for i, row in enumerate(turns)),
    )
    result = {
        "notebook": inputs["notebook"], "inputs_sha256": ref.digest(folder / "inputs.json"),
        "browser": render["browser"], "seed": practice["seed"], "seconds": practice["game_s"],
        "first_picture": turns[0]["image_sha256"], "steps": len(turns), "receipts": len(turns) - 1,
        "pictures": len(frames), "opening": start, "failures": failures,
        "actions": dict(Counter(row["tool"] for row in turns)),
        "evidence": {key: ref.digest(game / key) for key in (
            "pictures.json", "camera-requests.jsonl", "turns.jsonl", "practice.json", "gga_run_details.json"
        )},
    }
    if name == "drop":
        lights = {f: image["lamps"] for f, image in frames.items()}
        drops = [ref.check_drop(turns, i, lights) for i, row in enumerate(turns) if row["tool"] == "drag"]
        placed = [d["placed"] for d in drops if d["verified"]]
        moving = [row for row in turns if row["held"]["buttons"] or any(s["buttons"] for s in row["program"])]
        skips = sum(row["tool"] == "skip" for row in moving)
        failures.update(interruptions=len(moving) - skips, unverified_drags=len(drops) - len(placed),
                        inconsistent_lamps=placed != list(range(1, turns[-1]["lamps"] + 1)))
        result.update(verified=len(placed), drops=drops, moving_decisions=len(moving), moving_skips=skips)
    else:
        shots = [check_shot(ref, turns, i, frames) for i, row in enumerate(turns)
                 if row["tool"] == "click" and i != first]
        hits = [s["lane"] for s in shots if s["verified"]]
        marks = frames[turns[-1]["frame"]]["marks"]
        failures.update(
            incomplete_course=len(marks) != 14,
            inconsistent_lamps=hits != [i + 1 for i, mark in enumerate(marks) if mark == "H"],
            changed_lights=sum(not b["marks"].startswith(a["marks"]) for a, b in pairwise(frames.values())),
        )
        result.update(verified=len(hits), shots=shots, lamps=marks,
                      accuracy=len(hits) / len(shots) if shots else None)
    return result


def compare(args, ref):
    before, after = (ref.read(folder / "inputs.json") for folder in (args.before, args.after))
    if (before["notebook"] != CONTROL or after["notebook"] == CONTROL
            or before != {**after, "notebook": CONTROL}):
        raise ValueError("Expected the pinned control and a distinct revision with matching fixture inputs")
    old = measure(ref, args.name, args.before, before)
    new = measure(ref, args.name, args.after, after)
    if any(old[key] != new[key] for key in ("browser", "seed", "seconds", "first_picture")):
        raise ValueError("Different browser, seed, duration or opening picture")
    clean = all(not any(run["failures"].values()) for run in (old, new))
    passed = clean and new["verified"] >= 8 and new["verified"] > old["verified"]
    if args.name == "aim":
        passed = passed and new["accuracy"] >= .90
    report = args.after / "comparison.json"
    results = {"game": args.name, "control": old, "candidate": new, "passed": passed}
    if report.exists():
        if ref.read(report) != results:
            raise ValueError("The saved comparison differs from the recordings")
    else:
        ref.write(report, results)
    print(json.dumps(results))
    if not passed:
        raise SystemExit("Opening comparison missed a threshold")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    record = commands.add_parser("play")
    for key in ("runs", "benchmarks", "notebook", "output"):
        record.add_argument(key, type=Path)
    record.add_argument("name", choices=GAMES)
    judge = commands.add_parser("compare")
    judge.add_argument("benchmarks", type=Path)
    judge.add_argument("name", choices=GAMES)
    judge.add_argument("before", type=Path)
    judge.add_argument("after", type=Path)
    args = parser.parse_args()
    ref = load_referee(args.benchmarks)
    if args.command == "play":
        play(args, ref)
    else:
        compare(args, ref)


if __name__ == "__main__":
    main()
