"""Regrade and replay the 27 winning recordings from issues 389 through 391."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory


PINS = {
    "history.py": "8958f73fa4eb8861d40f9c1e3a7e66cc5ce58c281587bd1b96183e23c40a0dc9",
    "prepare.py": "590f97236422cf66efc9ec5da2119529908c6b7c90d8e6c96d6f06099c87e1b4",
    "build.json": "67e0bcfd0a8fb72c866dbe9b19c0d4b9bf40f063136cf8373e5066694c019cfc",
    "evaluation.patch": "36d1fe5e097584c51e3dd31cb04a2fe40165c44a42ec3468f8e80cdef76552c0",
    "selection.json": "f43f9b9f3e03cdf7365cb8127d4d48b7eddbedc0ca0855768410a1d2201d031f",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def regrade(benchmarks, kit, work, earlier):
    previous = benchmarks / "motion-binding"
    references, recordings = earlier["regrade"](benchmarks, kit, work)

    # Both #391 archives include the opening controls and both players. Restore
    # and compare the complete grades before choosing the eight-point streams.
    prepare = run_path(str(previous / "prepare.py"))["prepare"]
    selection = read(previous / "selection.json")
    references["motion-binding"] = {}
    for group, pins in selection["comparisons"].items():
        source = previous / group
        lab = work / "motion-binding" / group
        prepare(group, benchmarks, previous / "build.json", lab)
        for file in ("registration.json", "controls.json"):
            copyfile(source / file, lab / file)
        run_path(str(lab / "archive.py"))["unpack"](source / "cameras", lab)
        compare = run_path(str(lab / "grade.py"))["compare"]
        result = compare(lab, benchmarks, kit, pins["registration"])
        assert digest(source / "results.json") == pins["results"]
        assert result == read(source / "results.json"), group
        references["motion-binding"][group] = dict(registration=pins["registration"], results=pins["results"])
        for name, pair in result["games"].items():
            card = pair["players"]["trial"]
            assert card["notebook"] == selection["challenger"]
            if card["score"] == 8:
                recordings[f"{group}/{name}-trial"] = lab / "pairs" / f"{name}-trial", card
    assert len(recordings) == 27
    return references, recordings


def check(benchmarks, kit, book, work):
    previous = benchmarks / "motion-binding"
    for path, pin in PINS.items():
        assert digest(previous / path) == pin, path
    earlier = run_path(str(previous / "history.py"))
    for path, pin in earlier["PINS"].items():
        assert digest(benchmarks / path) == pin, path
    retention = run_path(str(benchmarks / "visible-controls/retention.py"))
    for key in ("CELLS", "CAMERA", "RECEIPTS", "HELPERS"):
        path = retention[key]
        assert digest(benchmarks / path) == retention["PINS"][path], path

    # Load the candidate without any of the graders' import paths.
    initial_path = sys.path.copy()
    references, recordings = regrade(benchmarks, kit, work, earlier)
    stage = Path.cwd()
    sys.path[:] = [str(stage), str(kit), *initial_path]
    receipts = run_path(str(benchmarks / retention["RECEIPTS"]))
    camera = run_path(str(benchmarks / retention["CAMERA"]))["camera_turns"]
    notebook = digest(book)
    modules = receipts["restore"](book, benchmarks / retention["CELLS"], stage)
    code = ["".join(c["source"]) for c in read(book)["cells"] if c["cell_type"] == "code"]
    native = run_path(str(benchmarks / retention["HELPERS"]))["compile_helpers"](code[-2])
    assert len(native) == 8 and digest(book) == notebook

    games = {}
    for key, (folder, card) in recordings.items():
        # Circuit grades store a histogram in calls. The replay expects a count.
        expected = dict(card, calls=card["steps"])
        game = retention["check_game"](folder, expected, camera, receipts["replay"])
        assert game["recorded_notebook"] == card["notebook"], key
        game["original_score"] = card["score"]
        game["original_relay_ms"] = card["relay_ms"]
        game["passed"] = game["passed"] and game["replay_and_validation_ms"]["over_200ms"] == 0
        games[key] = game
    loaded = receipts["loaded_files"](stage, modules, kit)
    totals = {key: sum(game[key] for game in games.values())
              for key in ("verified_requests", "camera_samples", "verified_receipts", "callbacks", "matching_actions")}
    assert (totals["verified_requests"], totals["camera_samples"], totals["verified_receipts"]) == (4023, 16092, 3996)
    return dict(notebook=notebook, references=references, native=native, loaded=loaded,
                games=games, streams=len(games), **totals,
                mismatches=sum(len(game["differences"]) for game in games.values()),
                over_200ms=sum(game["replay_and_validation_ms"]["over_200ms"] for game in games.values()),
                passed=all(game["passed"] for game in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "notebook", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    if args.output.exists():
        cli.error("Choose a fresh output file")
    with TemporaryDirectory() as work, TemporaryDirectory() as stage, chdir(stage):
        report = check(args.benchmarks, args.kit, args.notebook, Path(work))
    with args.output.open("x") as output:
        print(json.dumps(report, indent=2, allow_nan=False), file=output)
    print(report["streams"], "streams,", report["matching_actions"], "matches,",
          report["mismatches"], "differences,", report["over_200ms"], "late replays")
    if not report["passed"]:
        raise SystemExit(1)
