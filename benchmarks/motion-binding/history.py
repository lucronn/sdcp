"""Replay the 22 winning browser recordings from issues 389 and 390 independently."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


STUDIES = {"parent": "first-moves", "trial": "motion-controls"}
GROUPS = ("known", "fresh", "unseen")
# Each signed-off selection fixes the registration and results hashes for its groups.
PINS = {
    "first-moves/selection.json": "61db6ab25821cb5354685dd0e5af0ec62aa2cd2ec26d856924f2403108700a4a",
    "first-moves/prepare.py": "9db62a07827ae859a04a9ce56e3b700ddb9fea1d0c256c35ec523b61f5083a5a",
    "first-moves/evaluation.patch": "250ca8aea08c275711da350d2a78b647310fc426a09a0201e72562ca6870be80",
    "motion-controls/selection.json": "008c12ec5c543e560e09f5e4263981389e186d58343e6dced7fcb154c4f85f8b",
    "motion-controls/prepare.py": "a37b8774ab01e1612cef3bbd058a8868eeb259c66b44114be24e4e316dc253bd",
    "motion-controls/evaluation.patch": "8e44e04080dbf21f17bc079711f01d089526cc9a782c04cef759c0518e5a6919",
    "visible-controls/retention.py": "ddf6cc1fcdf71d11b093be8c16d9c987f08b73ca19b42a0b2577db7c1c7074be",
}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def regrade(benchmarks, kit, work):
    """Restore each study's own trial archive once and remeasure each winning stream."""
    references, recordings = {}, {}
    for role, study in STUDIES.items():
        base = benchmarks / study
        selection = read(base / "selection.json")
        prepare = run_path(str(base / "prepare.py"))["prepare"]
        references[study] = {}
        for group in GROUPS:
            source = base / group
            pins = selection["comparisons"][group]
            for key in ("registration", "results"):
                assert digest(source / f"{key}.json") == pins[key], (study, group, key)
            plan = read(source / "registration.json")
            results = read(source / "results.json")
            assert results["registration"] == pins["registration"]
            assert plan["books"]["trial"] == selection["challenger"]
            references[study][group] = dict(registration=pins["registration"], results=pins["results"])

            lab = work / study / group
            prepare(group, benchmarks, base / "build.json", lab, None)
            judge = run_path(str(lab / "grade.py"))
            inputs = judge["driver"]["inputs"](benchmarks, kit)
            assert all(plan[key] == value for key, value in inputs.items()), (study, group)
            run_path(str(lab / "archive.py"))["unpack"](source / "cameras", lab)
            tools = judge["readers"](benchmarks, kit)
            for name, case in plan["cases"].items():
                card = results["games"][name]["players"]["trial"]
                if card["score"] != 8:
                    continue
                key = f"{group}/{name}-{role}"
                folder = lab / "pairs" / f"{name}-trial"
                # The two cargo runs delivered different images. Each has its own clock and receipts.
                measured, _, _ = judge["measure"](
                    folder, case, plan["books"]["trial"], plan["agents"]["trial"]["agent.py"], tools
                )
                assert measured == card, key
                recordings[key] = folder, card
    assert len(recordings) == 22
    return references, recordings


def check(benchmarks, kit, book, work):
    for path, pin in PINS.items():
        assert digest(benchmarks / path) == pin, path
    retention = run_path(str(benchmarks / "visible-controls/retention.py"))
    for key in ("CELLS", "CAMERA", "RECEIPTS", "HELPERS"):
        path = retention[key]
        assert digest(benchmarks / path) == retention["PINS"][path], path

    # Remove the grading tools' import paths before loading the candidate.
    initial_path = sys.path.copy()
    references, recordings = regrade(benchmarks, kit, work)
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
        # Circuit grades use 'calls' for the histogram. The replay reader expects a count.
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
    assert (totals["verified_requests"], totals["camera_samples"], totals["verified_receipts"]) == (3278, 13112, 3256)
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
