"""Play one notebook on a numbered board. Omit --play to remeasure the recording."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


PINS = {
    "judge.py": "fdebd9a6a7cdccb64c17cf61bea49ac24920469a759eb7e8e842398752e492b6",
    "paired_seed.py": "c1e711ff6aefb05573e653999aaa6ea54d63736e0659c186b6e3be537034f081",
    "fresh.json": "dba7409709ab7bd492c28055a7fe9836c7e05d4d314747088db7580fb31e1c13",
}


def load_referee(benchmarks, reader):
    settled = benchmarks / "settled-slides"
    for name, pin in PINS.items():
        if sha256((settled / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"Changed settled-slides input {name}")
    sys.path.insert(0, str(settled))
    import paired_seed

    for name, pin in paired_seed.SOURCES.items():
        source = (reader if name == "agent.py" else benchmarks) / name
        if sha256(source.read_bytes()).hexdigest() != pin:
            raise ValueError(f"Changed referee or reader {name}")
    moves = run_path(str(benchmarks / "unfamiliar-game-coverage/play_moves.py"))
    return paired_seed, moves


def require_coverage(folder, result):
    summary = result["summary"]
    measured = result["original_measure"]
    detail, = json.loads((folder / "game/gga_run_details.json").read_bytes())["per_game_results"]
    cadence = detail["cadence_stats"]
    if not (
        measured["steps"] == cadence["replies"] == 149 and measured["receipts"] == 148
        and summary["camera_frames"] == 596 and not summary["missing_decisions"]
        and not summary["bad_receipt_frames"] and not any(measured["failures"].values())
        and not detail["action_errors"] and not measured["outcome"]["agent_errors"]
        and not any(cadence[key] for key in ("behind", "refused", "replaced", "dropped", "relaunches", "reloads"))
        and summary["attempts"] == measured["actions"].get("press_key", 0) == len(result["attempts"])
        and summary["attempts"] == summary["verified"] + summary["no_ops"] + summary["unknown"]
    ):
        raise ValueError(f"Incomplete camera or input coverage in {folder}")


def main():
    if not __debug__:
        raise RuntimeError("The public referee requires Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runs", "benchmarks", "output"):
        parser.add_argument(name, type=Path, metavar=name.upper())
    parser.add_argument("--salt", required=True)
    parser.add_argument("--play", type=Path, metavar="NOTEBOOK")
    args = parser.parse_args()
    runs, benchmarks, output = args.runs.resolve(), args.benchmarks.resolve(), args.output.resolve()
    reader = runs / "bar-redraw-20261227/trial/installed"
    paired, moves = load_referee(benchmarks, reader)
    first = moves["read"](benchmarks / "unfamiliar-game-coverage/movement.json")["numbers"]["candidate"]
    second = moves["read"](benchmarks / "settled-slides/fresh.json")["control"]["original_measure"]
    paired.SALT = args.salt
    folder = output / "numbers"
    target = output / "result.json"
    if args.play:
        notebook = moves["digest"](args.play)
        output.mkdir(parents=True)
        paired.play(folder, args.play.resolve(), runs, benchmarks, moves)
    else:
        notebook = moves["read"](folder / "inputs.json")["notebook"]

    # The paired referee requires a distinct reference seed, even on a replay.
    reference = second if args.salt == first["seed_salt"] else first
    result = paired.score(folder, reader, benchmarks, moves, notebook, reference)
    encoded = (json.dumps(result, indent=2, allow_nan=False) + "\n").encode()
    if target.exists():
        if target.read_bytes() != encoded:
            raise ValueError(f"Remeasurement differs from {target}")
    else:
        with target.open("xb") as stream:
            stream.write(encoded)
    print(json.dumps(result["summary"]), flush=True)
    measured = result["original_measure"]
    print("seed", measured["seed"], "result.json", sha256(encoded).hexdigest(), flush=True)
    if measured["browser"] != first["browser"]:
        raise ValueError("Browser differs from the original comparison")
    for prior in (first, second):
        if args.salt == prior["seed_salt"]:
            if any(measured[key] != prior[key] for key in ("seed", "first_picture")):
                raise ValueError("Starting board differs from the original comparison")
        elif measured["seed"] == prior["seed"]:
            raise ValueError("New salt repeats a known seed")
    require_coverage(folder, result)


if __name__ == "__main__":
    main()
