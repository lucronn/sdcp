"""Play one fresh matched pair or independently remeasure those saved cameras."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copytree, ignore_patterns
import subprocess
import sys
from zlib import crc32

from judge import PINS, camera, reconcile


SALT = "settled-slides-pair-20261228"
SOURCES = {
    **PINS,
    "unfamiliar-paddle/play.py": "ec4b4069eff548521129b7c794bd7175d16b86e2646fb950eaa95e13f1c68cee",
    "worded-game-starts/direction-bindings/play.py": "b9db12b7863a9797752b6fb7e91578bb4c3a628e3441d1287be25fd68d14b840",
}
NOTEBOOKS = {
    "control": "dc80406f5258e4459cfd81596d437bf0e9db724d894124864bf05bc228174742",
    "trial": "da07c86f705c7b77a9cae022a5469fbf9027d23531aa55c11bf3d4da513c7c66",
}


def play(folder, notebook, runs, benchmarks, moves):
    # Mirror play_moves.play, changing only its fixed seed salt.
    verb, keys, assets, seconds = moves["CASES"]["numbers"]
    fixture = run_path(str(benchmarks / "worded-game-starts/direction-bindings/play.py"))
    controls = moves["table"](verb, keys)
    fixture["CASES"]["numbers"] = controls
    released = runs / "bar-redraw-20261227"
    kit = folder / "kit"
    folder.mkdir(parents=True)
    copytree(released / "rebuilt/selected/kit", kit,
             ignore=ignore_patterns("assets", "__pycache__", ".git"))
    game = fixture["install"](kit, "numbers", runs / assets)
    moves["write"](folder / "inputs.json", {
        "notebook": moves["digest"](notebook), "date": fixture["DATE"], "seed_salt": SALT,
        "seconds": seconds, "game": game, "controls": controls,
        "kit": {str(p.relative_to(kit)): moves["digest"](p) for p in sorted(kit.rglob("*")) if p.is_file()},
    })
    with (folder / "game.log").open("x") as log:
        subprocess.run([
            sys.executable, "-B", benchmarks / "unfamiliar-paddle/play.py", released / "trial/installed",
            kit, notebook, folder / "game", game, "--minutes", str(seconds / 60),
            "--day", fixture["DATE"], "--seed-salt", SALT,
        ], check=True, stdout=log, stderr=subprocess.STDOUT)
    print(folder.parent.name, moves["read"](folder / "game/practice.json")["steps"], flush=True)


def sparse_camera(game, rows, confirmed, missing):
    """Keep absent JPEGs empty. The original camera validator requires a full grid."""
    pictures = json.loads((game / "pictures.json").read_bytes())
    requests = map(json.loads, (game / "camera-requests.jsonl").read_bytes().splitlines())
    hashes = dict.fromkeys(range(1, rows[-1]["frame"] + 1))
    bad = []
    grid = (frame for frame in range(4, 600, 4) if frame not in missing)
    for i, (frame, row, picture, request) in enumerate(zip(grid, rows, pictures, requests, strict=True)):
        fields = request["fields"]
        if not (
            frame == row["frame"] == picture["frame"] == request["frame"]
            and fields["info"]["controls"] == pictures[0]["info"]["controls"]
            and fields["info"]["fps"] == 20 and fields["info"]["grid_frames"] == 4
            and fields["last_action"] == row["previous"]
            and len(picture["recent"]) == 4 and picture["image"] == picture["recent"][-1][1]
        ):
            raise ValueError(f"Inconsistent camera journal at {frame}")
        for number, (time, digest) in enumerate(picture["recent"], frame - 3):
            if abs(time * 20 - number) > 1e-6 or len(digest) != 64 or not all(c in "0123456789abcdef" for c in digest):
                raise ValueError(f"Invalid camera image at {number}")
            if sha256((game / "pictures" / (digest + ".jpg")).read_bytes()).hexdigest() != digest:
                raise ValueError(f"JPEG mismatch at {number}")
            hashes[number] = digest
        if not i:
            continue
        prior = rows[i - 1]
        keys = [prior["key"]] if prior["tool"] == "press_key" else []
        program = fields["program"]
        if not (
            confirmed(row["previous"], prior["tool"], frame)
            and picture["held"]["keys"] == keys and (program[0]["keys"] if program else []) == keys
            and (not keys or prior["params"] == {"key": keys[0]}
                 and program[0]["start_frame"] == frame and program[0]["end_frame"] == frame + 2)
        ):
            bad.append(frame)
    return hashes, bad


def score(folder, reader, benchmarks, moves, notebook, original):
    measured = moves["measure"](folder, benchmarks, reader)
    inputs = moves["read"](folder / "inputs.json")
    game = folder / "game"
    detail, = moves["read"](game / "gga_run_details.json")["per_game_results"]
    seed = crc32(f"{SALT}:{inputs['game']}".encode())
    for name in ("kit_sha256", "date", "controls", "seconds"):
        if measured[name] != original[name]:
            raise ValueError(f"Unexpected {name} in {folder}")
    if not (
        measured["notebook"] == notebook and measured["seed_salt"] == SALT
        and measured["seed"] == seed != original["seed"]
        and detail["elapsed_s"] == detail["render_stats"]["game_s"] == 30
        and detail["render_stats"]["headless"] and detail["picture_stats"]["drawn"] == 600
    ):
        raise ValueError(f"Invalid seed, notebook, or clock in {folder}")
    referee = run_path(str(benchmarks / "animated-number-merge/check.py"))
    rows = referee["read_pictures"](game, reader)
    missing = measured["missing_frames"]
    if missing:
        hashes, bad = sparse_camera(game, rows, referee["confirmed"], missing)
    else:
        hashes, bad = camera(game, rows, referee["confirmed"])
    attempts = reconcile(game, rows, hashes, bad + missing, referee)
    for item in attempts:
        if any(item["frame"] < gap <= item["frame"] + 12 for gap in missing):
            if item["outcome"] != "unknown":
                raise ValueError("A missing view received credit")
            item["reason"] = "missing camera interval"
    counts = Counter(item["outcome"] for item in attempts)
    summary = {
        "camera_frames": sum(bool(digest) for digest in hashes.values()), "bad_receipt_frames": bad,
        "attempts": len(attempts), "missing_decisions": missing,
        "verified": counts["verified"], "no_ops": counts["no_op"], "unknown": counts["unknown"],
        "merge_points": sum(item["gain"] for item in attempts),
        "verified_at_boundary": sum(a["outcome"] == "verified" and "crossing_frame" in a for a in attempts),
        "unresolved": {str(a["frame"]): a["reason"] for a in attempts if a["outcome"] == "unknown"},
    }
    clocks = [row["preceding_gap_clock"] for row in rows if "preceding_gap_clock" in row]
    gaps = [{"issued_frame": c["issued_frame"], "missed": c["missed"], **c["intervals"]} for c in clocks]
    return {"summary": summary, "original_measure": measured, "attempts": attempts, "gap_clocks_ns": gaps}


def compare(output, reader, benchmarks, moves):
    original = moves["read"](benchmarks / "unfamiliar-game-coverage/movement.json")["numbers"]["candidate"]
    result = {"pins": SOURCES, "judge_sha256": moves["digest"](Path(__file__).with_name("judge.py"))}
    for name, notebook in NOTEBOOKS.items():
        folder = output / name / "numbers"
        result[name] = score(folder, reader, benchmarks, moves, notebook, original)
        print(name, json.dumps(result[name]["summary"]), flush=True)
    left, right = (result[name]["original_measure"] for name in NOTEBOOKS)
    for field in ("browser", "seed", "first_picture"):
        if left[field] != right[field]:
            raise ValueError(f"Mismatched {field}")
    target = output / "paired.json"
    encoded = (json.dumps(result, indent=2) + "\n").encode()
    if target.exists():
        if target.read_bytes() != encoded:
            raise ValueError("Remeasurement differs from saved pair")
    else:
        with target.open("xb") as stream:
            stream.write(encoded)
    print("seed", left["seed"], "paired.json", sha256(encoded).hexdigest())
    for name in NOTEBOOKS:
        record = result[name]["original_measure"]
        if any(record["failures"].values()) or result[name]["summary"]["bad_receipt_frames"]:
            raise ValueError(f"Unconfirmed input coverage in {name}")
    if left["missing_frames"] or right["missing_frames"]:
        raise SystemExit("Incomplete camera coverage. Both measurements retained in paired.json")


def main():
    if not __debug__:
        raise RuntimeError("The public referee requires assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runs", "benchmarks", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--play", nargs=2, type=Path, metavar=("CONTROL", "TRIAL"))
    args = parser.parse_args()
    runs, benchmarks, output = args.runs.resolve(), args.benchmarks.resolve(), args.output.resolve()
    reader = runs / "bar-redraw-20261227/trial/installed"
    for name, pin in SOURCES.items():
        source = (reader if name == "agent.py" else benchmarks) / name
        if sha256(source.read_bytes()).hexdigest() != pin:
            raise ValueError(f"Changed referee or reader {name}")
    moves = run_path(str(benchmarks / "unfamiliar-game-coverage/play_moves.py"))
    if args.play:
        if list(map(moves["digest"], args.play)) != list(NOTEBOOKS.values()):
            raise ValueError("Changed control or trial notebook")
        output.mkdir()
        for label, book in zip(NOTEBOOKS, args.play, strict=True):
            play(output / label / "numbers", book.resolve(), runs, benchmarks, moves)
    compare(output, reader, benchmarks, moves)


if __name__ == "__main__":
    main()
