"""Regrade and replay the 31 winning recordings from issues 389 through 392."""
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
    "history.py": "e2cb4f3ca602a703cca3b174199fd376957a43ac34b7e3368cd41f9dc4e90393",
    "prepare.py": "1fca210fec9899229e7e69db95e16840a202eeb867fe29374e6d538ceaf2fd27",
    "build.json": "115e18f133564afb0722bd9025968bbecfc5b64df6d34c35fa667e5ad12ea55a",
    "evaluation.patch": "1be7761bf0d5690fb669e388f4ec20da1d885a97a90a90b79c164aa2187cfbc2",
    "selection.json": "4b2500b4b6a30f5c89f956921f263151af1f827af674f31149e9e50fc747e203",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def regrade(benchmarks, kit, work, earlier):
    # #392 pins the files inside #391. The #391 grader pins its dependencies
    # relative to the benchmarks directory and supplies the first 22 streams.
    binding = benchmarks / "motion-binding"
    for path, pin in earlier["PINS"].items():
        assert digest(binding / path) == pin, path
    original = run_path(str(binding / "history.py"))
    for path, pin in original["PINS"].items():
        assert digest(benchmarks / path) == pin, path
    references, recordings = earlier["regrade"](benchmarks, kit, work, original)

    # Both #392 archives include the opening controls and both players. Restore
    # and compare the complete grades before choosing the eight-point streams.
    previous = benchmarks / "motion-roles"
    prepare = run_path(str(previous / "prepare.py"))["prepare"]
    selection = read(previous / "selection.json")
    references["motion-roles"] = {}
    for group, pins in selection["comparisons"].items():
        source = previous / group
        lab = work / "motion-roles" / group
        prepare(group, benchmarks, previous / "build.json", lab)
        for file in ("registration.json", "controls.json"):
            copyfile(source / file, lab / file)
        run_path(str(lab / "archive.py"))["unpack"](source / "cameras", lab)
        compare = run_path(str(lab / "grade.py"))["compare"]
        result = compare(lab, benchmarks, kit, pins["registration"])
        assert digest(source / "results.json") == pins["results"]
        assert result == read(source / "results.json"), group
        references["motion-roles"][group] = dict(registration=pins["registration"], results=pins["results"])
        for name, pair in result["games"].items():
            card = pair["players"]["trial"]
            assert card["notebook"] == selection["challenger"]
            if card["score"] == 8:
                key = f"{group}/{name}-trial"
                assert key not in recordings, key
                recordings[key] = lab / "pairs" / f"{name}-trial", card
    assert len(recordings) == 31
    return references, recordings


def check(benchmarks, kit, book, work):
    previous = benchmarks / "motion-roles"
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
    assert (totals["verified_requests"], totals["camera_samples"], totals["verified_receipts"]) == (4619, 18476, 4588)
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
