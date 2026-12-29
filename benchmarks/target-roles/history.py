"""Regrade and replay the 41 winning recordings from issues 389 through 394."""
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
    "history.py": "c1092c0912c88ec53276fd85b96a01b4905ad8c8c38a4f84fd093a78d753aaf4",
    "prepare.py": "a844fb0bbf4d277896e71e03b4869dc41d8e0438443419890ee0ae21cc1cbfa3",
    "build.json": "51b594b134755686095306341cd04f21efdbe0335edeb24369dbfaf34e3b099b",
    "evaluation.patch": "361b795f5456176b903a3558f966385946e62cb024f2292bc865ea0a769a1888",
    "selection.json": "52bd6594cdca8b061c5de819661e4b0eeede415c0aefc8cf40c2819bdd221470",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def regrade(benchmarks, kit, work, earlier):
    # The #394 grader restores the first 35 streams using the pinned #393 files.
    evidence = benchmarks / "motion-evidence"
    for path, pin in earlier["PINS"].items():
        assert digest(evidence / path) == pin, path
    original = run_path(str(evidence / "history.py"))
    references, recordings = earlier["regrade"](benchmarks, kit, work, original)

    # Only the registered comparisons count. The rewritten instructions in
    # the separate diagnostic archive were chosen after seeing the scores.
    previous = benchmarks / "motion-tracks"
    prepare = run_path(str(previous / "prepare.py"))["prepare"]
    selection = read(previous / "selection.json")
    build = read(previous / "build.json")
    assert selection["challenger"] == build["notebook"]
    assert selection["local_player"] == selection["parent"] == build["parent"]
    assert set(selection["comparisons"]) == {"rematch", "transfer"}
    references["motion-tracks"] = {}
    for group, pins in selection["comparisons"].items():
        source = previous / group
        lab = work / "motion-tracks" / group
        assert digest(source / "registration.json") == pins["registration"], group
        assert digest(source / "results.json") == pins["results"], group
        prepare(group, benchmarks, previous / "build.json", lab)
        for file in ("registration.json", "controls.json"):
            copyfile(source / file, lab / file)
        run_path(str(lab / "archive.py"))["unpack"](source / "cameras", lab)
        compare = run_path(str(lab / "grade.py"))["compare"]
        result = compare(lab, benchmarks, kit, pins["registration"])
        assert result["registration"] == pins["registration"]
        assert result == read(source / "results.json"), group
        references["motion-tracks"][group] = dict(registration=pins["registration"], results=pins["results"])
        for name, pair in result["games"].items():
            card = pair["players"]["trial"]
            assert card["notebook"] == selection["challenger"]
            if card["score"] == 8:
                key = f"{group}/{name}-trial"
                assert key not in recordings, key
                recordings[key] = lab / "pairs" / f"{name}-trial", card
    assert len(recordings) == 41
    return references, recordings


def check(benchmarks, kit, book, work):
    previous = benchmarks / "motion-tracks"
    for path, pin in PINS.items():
        assert digest(previous / path) == pin, path
    earlier = run_path(str(previous / "history.py"))
    initial_path = sys.path.copy()
    references, recordings = regrade(benchmarks, kit, work, earlier)
    retention = run_path(str(benchmarks / "visible-controls/retention.py"))
    for path, pin in retention["SDK"].items():
        assert digest(kit / path) == pin, path
    for key in ("CELLS", "CAMERA", "RECEIPTS", "HELPERS"):
        path = retention[key]
        assert digest(benchmarks / path) == retention["PINS"][path], path

    # Load the candidate without any of the graders' import paths.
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
    assert (totals["verified_requests"], totals["camera_samples"], totals["verified_receipts"]) == (6109, 24436, 6068)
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
