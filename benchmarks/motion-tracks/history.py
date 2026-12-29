"""Regrade and replay the 35 winning recordings from issues 389 through 393."""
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
    "history.py": "a7ed1726c1d34f2cdc540133b54f7f037be90b49c9b36d78bacc235e17d3e58e",
    "prepare.py": "5753af05d592cc5ab3b655dc551d2506c65ef418640fe70cb289ad353ae9a585",
    "build.json": "330a842a14ac4db40e57943f9f2dd793e172d859bfd0f05316708b241070fb29",
    "evaluation.patch": "40e3faf1a8f0df41c0fa8c2f10f1093f90800b9ec36811efb9b2c5848628bce4",
    "selection.json": "2c9c25307fe487e4a939c6c12524bed8de7f110374042b30f31b6e168fac1bbe",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def regrade(benchmarks, kit, work, earlier):
    # The #393 grader restores the first 31 streams using the pinned #392 files.
    roles = benchmarks / "motion-roles"
    for path, pin in earlier["PINS"].items():
        assert digest(roles / path) == pin, path
    original = run_path(str(roles / "history.py"))
    references, recordings = earlier["regrade"](benchmarks, kit, work, original)

    # Both #393 archives include the opening controls and both players. Restore
    # and compare the complete grades before choosing the eight-point streams.
    previous = benchmarks / "motion-evidence"
    prepare = run_path(str(previous / "prepare.py"))["prepare"]
    selection = read(previous / "selection.json")
    build = read(previous / "build.json")
    assert selection["challenger"] == build["notebook"]
    assert selection["local_player"] == build["parent"]
    references["motion-evidence"] = {}
    for group, pins in selection["comparisons"].items():
        source = previous / group
        lab = work / "motion-evidence" / group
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
        references["motion-evidence"][group] = dict(registration=pins["registration"], results=pins["results"])
        for name, pair in result["games"].items():
            card = pair["players"]["trial"]
            assert card["notebook"] == selection["challenger"]
            if card["score"] == 8:
                key = f"{group}/{name}-trial"
                assert key not in recordings, key
                recordings[key] = lab / "pairs" / f"{name}-trial", card
    assert len(recordings) == 35
    return references, recordings


def check(benchmarks, kit, book, work):
    previous = benchmarks / "motion-evidence"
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
    assert (totals["verified_requests"], totals["camera_samples"], totals["verified_receipts"]) == (5215, 20860, 5180)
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
