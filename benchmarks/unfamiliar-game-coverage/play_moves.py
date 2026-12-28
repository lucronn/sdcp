"""Play the scored notebook or its challenger on two pinned public fixtures.

Use the Python environment specified by practice_notebook.py. Give each run a
new output directory, then use the candidate directory with --compare CONTROL.
The referee only reads completed runs.
"""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from math import ceil
from pathlib import Path
from runpy import run_path
from shutil import copytree, ignore_patterns
import subprocess
import sys


CONTROL = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"
CASES = {
    "walk": ("Walk", "ASWD", "read-movement-bindings-20261225/mac/walk-trial/package/kit/assets/board-1", 45),
    "numbers": ("Slide", "HJKL", "number-merge-gateway-20261220/source", 30),
}


def table(verb, keys):
    lines = ["| Action | Key |", "| --- | --- |"]
    for direction, key in zip(("left", "down", "up", "right"), keys, strict=True):
        lines.append(f"| {verb} {direction} | {key} |")
    return "\n".join(lines)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x") as output:
        print(json.dumps(value, indent=2), file=output)


def play(case, notebook, output, runs, benchmarks, fetch_assets=False):
    public = runs / "bar-redraw-20261227"
    source = public / "trial/installed"
    shipped = public / "rebuilt/selected/kit"
    fixture = run_path(str(benchmarks / "worded-game-starts/direction-bindings/play.py"))
    verb, keys, assets, seconds = CASES[case]
    controls = table(verb, keys)
    folder = output / case
    folder.mkdir()
    kit = folder / "kit"
    copytree(shipped, kit, ignore=ignore_patterns("assets", "__pycache__", ".git"))
    fixture["CASES"][case] = controls
    game = fixture["install"](kit, case, None if fetch_assets else runs / assets)
    salt = "bound-" + game
    write(folder / "inputs.json", {
        "notebook": digest(notebook),
        "date": fixture["DATE"],
        "seed_salt": salt,
        "seconds": seconds,
        "game": game,
        "controls": controls,
        "kit": {str(p.relative_to(kit)): digest(p) for p in sorted(kit.rglob("*")) if p.is_file()},
    })
    with (folder / "game.log").open("x") as log:
        subprocess.run([
            sys.executable, "-B", benchmarks / "unfamiliar-paddle/play.py", source, kit,
            notebook, folder / "game", game, "--minutes", str(seconds / 60),
            "--day", fixture["DATE"], "--seed-salt", salt,
        ], check=True, stdout=log, stderr=subprocess.STDOUT)
    print(case, read(folder / "game/practice.json")["steps"], flush=True)


def measure(folder, benchmarks, reader):
    """Check independent physical-key receipts and the observed changes on the board."""
    setup = read(folder / "inputs.json")
    game = folder / "game"
    practice = read(game / "practice.json")
    detail, = read(game / "gga_run_details.json")["per_game_results"]
    pictures = read(game / "pictures.json")
    rows = list(map(json.loads, (game / "turns.jsonl").read_bytes().splitlines()))
    verb, keys, _, seconds = CASES[folder.name]
    if not (
        setup["notebook"] == practice["notebook_sha256"]
        and setup["date"] == practice["practice_date"]
        and setup["seed_salt"] == practice["practice_seed_salt"]
        and setup["seconds"] == practice["game_s"] == seconds
        and setup["game"] == practice["game"] == detail["game_id"]
        and table(verb, keys) == setup["controls"] == pictures[0]["info"]["controls"]
        and practice["seed"] == detail["seed"]
        and len(rows) == len(pictures) == practice["steps"] == detail["steps"]
        and detail["status"] == "ok"
    ):
        raise ValueError(f"Incomplete or inconsistent run in {folder}")
    for path, pin in setup["kit"].items():
        if digest(folder / "kit" / path) != pin:
            raise ValueError(f"Changed input {path}")
    directions = dict(zip(
        keys.lower(), ("ArrowLeft", "ArrowDown", "ArrowUp", "ArrowRight"), strict=True
    ))
    checker = run_path(str(benchmarks / "animated-number-merge/check.py"))
    if folder.name == "walk":
        referee = run_path(str(benchmarks / "crate-pushing/score.py"))
        outcome = referee["audit"](game, seconds=seconds, arrow_directions=directions, include_history=True)
    else:
        # Decode both recordings with the same pinned reader, outside the participant.
        boards = checker["read_pictures"](game, reader)
        for row in boards:
            if row["key"]:
                row["key"] = directions[row["key"]]
        outcome = checker["summarize"](boards, seconds=seconds)
    times = sorted(row["relay_ms"] for row in rows)
    frames = [row["frame"] for row in rows]
    if frames != sorted(set(frames)):
        raise ValueError("Duplicated or reordered decisions")
    unconfirmed = sum(
        not checker["confirmed"](after["previous"], before["tool"], after["frame"])
        for before, after in pairwise(rows)
    )
    failures = {name: practice[name] for name in ("refused", "agent_errors", "dropped")}
    failures["timeouts"] = detail["render_stats"]["input_timeouts"]
    failures["unconfirmed"] = unconfirmed
    return {
        "notebook": setup["notebook"],
        "inputs_sha256": digest(folder / "inputs.json"),
        "kit_sha256": sha256(json.dumps(setup["kit"], sort_keys=True).encode()).hexdigest(),
        "date": setup["date"],
        "seed_salt": setup["seed_salt"],
        "seconds": seconds,
        "browser": detail["render_stats"]["browser"],
        "seed": practice["seed"],
        "controls": setup["controls"],
        "steps": len(rows),
        "actions": dict(Counter(row["tool"] for row in rows)),
        "first_picture": pictures[0]["image"],
        "missing_frames": sorted(set(range(4, 20 * seconds, 4)) - set(frames)),
        "receipts": len(rows) - 1,
        "failures": failures,
        "relay_ms": {f"p{pct}": times[ceil(len(times) * pct / 100) - 1] for pct in (50, 95, 99)},
        "evidence": {name: digest(game / name) for name in (
            "turns.jsonl", "pictures.json", "camera-requests.jsonl", "practice.json", "gga_run_details.json"
        )},
        "outcome": outcome,
    }


def compare(control, candidate, benchmarks, reader):
    results = {}
    for case in CASES:
        before = control / case
        after = candidate / case
        old_inputs = read(before / "inputs.json")
        new_inputs = read(after / "inputs.json")
        if old_inputs.pop("notebook") != CONTROL or new_inputs.pop("notebook") == CONTROL:
            raise ValueError("The comparison requires a scored control and a distinct candidate")
        if old_inputs != new_inputs:
            raise ValueError("The games, clock or instructions differ between runs")
        old = measure(before, benchmarks, reader)
        new = measure(after, benchmarks, reader)
        if any(old[field] != new[field] for field in ("browser", "seed", "first_picture")):
            raise ValueError("Browser version or starting board differs between runs")
        if case == "walk":
            win = new["outcome"]["win"]
            improved = old["outcome"]["win"] is None and win is not None and win["seconds"] <= 8
        else:
            count = new["outcome"]["move_outcomes"].get("verified", 0)
            improved = count >= 46 and count > old["outcome"]["move_outcomes"].get("verified", 0)
        clean = all(not any(x["failures"].values()) and not x["missing_frames"] for x in (old, new))
        results[case] = {"control": old, "candidate": new, "passed": improved and clean}
    if len({case["candidate"]["notebook"] for case in results.values()}) != 1:
        raise ValueError("Candidate changed between games")
    write(candidate / "comparison.json", results)
    for name, pair in results.items():
        print(name, pair["passed"], pair["control"]["actions"], pair["candidate"]["actions"])
    if not all(case["passed"] for case in results.values()):
        raise SystemExit("Movement comparison missed a threshold")


def main():
    if not __debug__:
        raise RuntimeError("The fixture and referee require Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, help="Competition checkout runs directory")
    parser.add_argument("benchmarks", type=Path, help="SDCP progress benchmarks directory")
    parser.add_argument("output", type=Path)
    parser.add_argument("--fetch-assets", action="store_true",
                        help="Fetch the pinned public fixture archives before starting the offline game")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--candidate", type=Path, help="Defaults to the selected baseline notebook")
    mode.add_argument("--compare", type=Path, metavar="CONTROL", help="Score existing runs against CONTROL")
    args = parser.parse_args()
    runs = args.runs.resolve()
    benchmarks = args.benchmarks.resolve()
    output = args.output.resolve()
    if args.compare:
        compare(args.compare.resolve(), output, benchmarks, runs / "bar-redraw-20261227/trial/installed")
        return
    notebook = (args.candidate or runs / "verified-notebooks/current.ipynb").resolve()
    if not args.candidate and digest(notebook) != CONTROL:
        raise ValueError("The baseline notebook differs from the scored entry")
    output.mkdir(parents=True)
    for case in CASES:
        play(case, notebook, output, runs, benchmarks, args.fetch_assets)


if __name__ == "__main__":
    main()
