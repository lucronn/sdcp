"""Bind the unseen instruction test to the qualified builds and apply the posted rule."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
study = run_path(str(HERE / "study.py"))
blind = run_path(str(HERE / "blind.py"))
digest = study["digest"]


def read(path):
    return json.loads(path.read_bytes())


def lock(args):
    root = args.out
    checks = root / "checks"
    players = {"parent": study["PARENT"], "candidate": digest(args.book51)}
    assert digest(args.book50) == players["parent"] != players["candidate"]
    manifest = read(args.book51.parent / "build.json")
    parent = read(args.book50.parent / "build.json")
    files = manifest["files"]
    assert files == {**parent["files"], "agent.py": files["agent.py"]} and files != parent["files"]
    report = read(checks / "qualification.json")
    assert report["notebook"] == report["normal_rebuild"] == manifest["notebook"] == players["candidate"]
    assert report["parent"] == manifest["previous"] == players["parent"]
    assert report["agent"] == files["agent.py"] and report["changed"] == ["agent.py"]
    assert report["qualifier"] == digest(HERE / "qualify.py")
    assert report["patch"] == manifest["patches"]["round-clauses.patch"] == digest(HERE / "round-clauses.patch")
    assert report["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert report["road_matches_previous"] and sum(report["retained_road_tests"].values()) == 77
    assert report["patch_builds"] == 2
    assert digest(checks / "commands.jsonl") == report["commands"]
    logs = [json.loads(row) for row in (checks / "commands.jsonl").read_bytes().splitlines()]
    assert len(logs) == 27 and all(row["exit"] == 0 for row in logs)
    for path, pin in report["reports"].items():
        assert digest(checks / path) == pin, path
    observed = report["language"]["candidate"]["both_forms"]
    assert observed["retry"] >= 50 and observed["first"] >= 14
    for role, pin in players.items():
        history = read(root / ("parent-history.json" if role == "parent" else "history.json"))
        assert history["candidate"] == pin and history["control"] == players["parent"]
        assert history["matches_fresh"] == 9568 and history["resets"] == 31
        if role == "parent":
            assert history["changed"] == []
    stock = read(root / "sample.json")
    assert stock["passed"] and stock["runs"]["challenger"]["notebook"] == players["candidate"]
    assert len(stock["comparison"]) == 4
    assert all(r["qualifies"] and r["matching_controls"] == r["matching_pictures"] == 149
               for r in stock["comparison"].values())
    for path in ("motion.json", "landing.json"):
        assert read(root / path)["notebook"] == players["candidate"]
    reports = ["checks/qualification.json", "history.json", "parent-history.json",
               "motion.json", "landing.json", "sample.json"]
    scripts = ["decision.py", "build.py", "qualify.py", "history.py", "study.py", "blind.py"]
    assert study["HEADS"] == blind["HEADS"]
    return dict(players=players, patch=report["patch"], heads=study["HEADS"], deck=blind["MIXED"],
                reports={path: digest(root / path) for path in reports},
                scripts={path: digest(HERE / path) for path in scripts},
                games=list(study["GAMES"]), source_registration=study["REGISTRATION"],
                thresholds=dict(mixed=15, practice=9, positives_gain=1, negatives=18,
                                false_retry=0, wins=2, losses=0, input_errors=0))


def select(root, frozen):
    assert read(root / "freeze.json") == frozen
    target = frozen["thresholds"]
    results = {}
    reports = {}
    for role, pin in frozen["players"].items():
        path = root / ("blind-" + role + ".json")
        audit = read(path)
        assert audit["notebook"] == pin
        assert audit["deck"] == frozen["deck"] and audit["heads"] == frozen["heads"]
        assert len(audit["results"]) == 48
        reports[role] = digest(path)
        results[role] = audit["counts"]
    matches = read(root / "summary.json")
    assert matches["players"] == frozen["players"] and matches["freeze"] == digest(root / "freeze.json")
    assert matches["registration"] == digest(root / "registration.json")
    assert matches["heads"] == frozen["heads"] and list(matches["games"]) == frozen["games"]
    assert matches["totals"]["steps"] == matches["totals"]["replayed"] == 3588
    scores = matches["outcomes"]
    before, after = results["parent"], results["candidate"]
    improvement = sum(after[key] - before[key] for key in ("mixed", "practice"))
    tests = dict(mixed=after["mixed"] >= target["mixed"],
                 practice=after["practice"] >= target["practice"],
                 gain=improvement >= target["positives_gain"],
                 negatives=after["negatives"] == target["negatives"] and after["false_launch"] == 0,
                 first_only=after["false_retry"] == target["false_retry"],
                 wins=scores["wins"] >= target["wins"],
                 losses=scores["losses"] <= target["losses"],
                 inputs=matches["totals"]["attempts_with_input_errors"] == target["input_errors"])
    selected = "candidate" if all(tests.values()) else "parent"
    return dict(freeze=matches["freeze"], players=frozen["players"], blind=reports, language=results,
                gain=improvement, summary=digest(root / "summary.json"), outcomes=scores,
                passed=tests, selected=frozen["players"][selected])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "decide", "check"))
    for field in ("book50", "book51", "out"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    args = cli.parse_args()
    frozen = lock(args)
    data = frozen if args.mode == "freeze" else select(args.out, frozen)
    path = args.out / ("freeze.json" if args.mode == "freeze" else "outcome.json")
    if args.mode == "check":
        assert data == read(path)
    else:
        with path.open("x") as stream:
            print(json.dumps(data, indent=2, allow_nan=False), file=stream)
    print(path.name, digest(path))
