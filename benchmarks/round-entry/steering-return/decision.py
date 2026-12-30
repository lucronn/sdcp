"""Lock a steering test, then apply its criteria to nine pairs of verified recordings."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
PARENT = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
PLAYER = "1cfd98e53d1e3a76611ef86494edd12f8a7b70b3a826cbf59e2c79ab28585a47"
PRIOR = "0d7252cf7e73496988bc0c3fdf189503ea857b5788f7d7170bfdbb00641a464f"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path, pin=None):
    data = path.read_bytes()
    if pin:
        assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def freeze(root, study):
    checks = root / "checks"
    qualification = read(checks / "qualification.json")
    assert qualification["parent"] == PARENT
    assert qualification["notebook"] == qualification["normal_rebuild"] == PLAYER
    assert qualification["changed"] == ["agent.py"] and qualification["patch_builds"] == 2
    assert qualification["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert sum(qualification["retained_road_tests"].values()) == 77
    assert qualification["language"]["candidate"]["matrix"] == 144
    assert len(qualification["reports"]) == 24
    for name, pin in qualification["reports"].items():
        assert digest(checks / name) == pin
    commands = checks / "commands.jsonl"
    assert digest(commands) == qualification["commands"]
    runs = [json.loads(line) for line in commands.read_bytes().splitlines()]
    assert len(runs) == 27 and all(row["exit"] == 0 for row in runs)
    build = read(root / "build.json")
    assert build["notebook"] == PLAYER and build["files"]["agent.py"] == qualification["agent"]
    assert qualification["patch"] == digest(HERE / "opening-timing.patch")
    replay = read(root / "replay.json")
    assert replay["player"] == PLAYER and replay["passed"]
    assert set(replay["paths"]) == {"registered", "start", "retry"}
    for row in replay["paths"].values():
        assert row["matched"] == 238 and row["frame_12"][1]["hold_ms"] == 400
        assert row["frame_956"] == ["press_key", {"key": "Space", "hold_ms": 100}]
    assert len(replay["negatives"]) == 7 and all(x == ["skip", {}] for x in replay["negatives"].values())
    history = read(root / "retained.json")
    assert history["candidate"] == PLAYER and history["control"] == PARENT
    assert history["resets"] == 31 and history["matches_fresh"] == 9568
    assert set(history["changed"]) <= set(study["GAMES"])
    scripts = ("study.py", "decision.py", "replay.py", "opening-timing.patch")
    reports = ("build.json", "imports.json", "checks/qualification.json", "replay.json", "retained.json")
    return dict(players=dict(parent=PARENT, candidate=PLAYER), source=study["SOURCE"], salt=study["SALT"],
                scripts={name: digest(HERE / name) for name in scripts},
                reports={name: digest(root / name) for name in reports},
                cohorts=["recovery", *study["FRESH"]], games=list(study["GAMES"]),
                thresholds=dict(recovery_minimum=6, restart_frame=956, wins=3, margin=2,
                                positive_to_zero=0, input_errors=0, sample_games=4))


def decide(args, lock, study):
    root = args.evidence
    rule = lock["thresholds"]
    assert read(root / "freeze.json") == lock
    previous = args.benchmarks / "round-entry/round-permission/decision.py"
    assert digest(previous) == PRIOR
    live_pair = run_path(str(previous))["live_pair"]
    totals, fresh, seeds = Counter(), Counter(), set()
    scores, summaries, wording = {}, {}, {}
    consistent = True
    for cohort in lock["cohorts"]:
        folder = root / cohort
        summary = read(folder / "summary.json")
        summaries[cohort] = digest(folder / "summary.json")
        plan = read(folder / "registration.json", summary["registration"])
        config = SimpleNamespace(evidence=root, cohort=cohort, benchmarks=args.benchmarks,
                                 comment=args.comment, pins=lock["players"])
        assert plan == study["registration"](config, read)
        assert summary["players"] == plan["players"] and summary["freeze"] == plan["freeze"]
        assert summary["games"].keys() == plan["games"].keys()
        variants = read(folder / "wording.json")
        assert variants["player"] == PLAYER and variants["registration"] == summary["registration"]
        assert variants["games"].keys() == plan["games"].keys()
        wording[cohort] = digest(folder / "wording.json")
        for paths in variants["games"].values():
            assert set(paths) == {"start", "retry"}
            if any(row["matched"] != 299 for row in paths.values()):
                consistent = False
        totals.update(summary["totals"])
        counts = Counter(wins=0, losses=0, ties=0)
        lost = 0
        scores[cohort] = {}
        for name, case in plan["games"].items():
            pair = summary["games"][name]
            delta = live_pair(folder, name, case, pair, summary)
            points = {role: arm["points"]["60"] for role, arm in pair["live"].items()}
            scores[cohort][name] = points
            seeds.add(case["seed"])
            counts["wins" if delta > 0 else "losses" if delta < 0 else "ties"] += 1
            lost += int(points["parent"] > 0 and points["candidate"] == 0)
            if cohort == "recovery":
                comparison = pair["comparison"]
                returned = (comparison["first_difference"] == rule["restart_frame"]
                            and comparison["left_action"] == ["skip", {}]
                            and comparison["right_action"] == ["press_key", {"key": "Space", "hold_ms": 100}]
                            and comparison["matched_pictures"] >= rule["restart_frame"]
                            and comparison["first_different_picture"] is not None)
                recovered = points["parent"] == 6 and points["candidate"] >= rule["recovery_minimum"]
        assert dict(counts) == summary["outcomes"] and lost == summary["positive_to_zero"]
        if cohort != "recovery":
            fresh.update(counts)
            fresh["positive_to_zero"] += lost

    assert len(seeds) == 9 and totals["minutes"] == 18
    assert totals["steps"] == totals["replayed"] == 5382
    assert totals["receipts"] == 5364 and totals["pictures"] == 21528
    sample = read(root / "sample.json")
    run = sample["runs"]["challenger"]
    assert run["notebook"] == PLAYER
    rows = run["relay_ms"]
    clean = (sample["passed"] and run["input_timeouts"] == 0 and len(rows) == rule["sample_games"]
             and all(row["count"] == 149 and row["receipts"] == 148 for row in rows.values()))
    estimate = read(root / "estimate.json")
    assert estimate["candidate"]["notebook"] == PLAYER
    gates = dict(restart=returned, recovery_score=recovered, sample=clean, wording=consistent,
                 inputs=totals["attempts_with_input_errors"] == rule["input_errors"],
                 wins=fresh["wins"] >= rule["wins"], margin=fresh["wins"] - fresh["losses"] >= rule["margin"],
                 retained_points=fresh["positive_to_zero"] == rule["positive_to_zero"])
    selected = "candidate" if all(gates.values()) else "parent"
    return dict(freeze=digest(root / "freeze.json"), comment=args.comment, summaries=summaries, wording=wording,
                sample=digest(root / "sample.json"), estimate=digest(root / "estimate.json"),
                scores=scores, fresh=dict(fresh), totals=dict(totals), recovery_comparison=comparison,
                gates=gates, selected=selected, notebook=lock["players"][selected])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "decide"))
    for key in ("benchmarks", "evidence"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("--comment", type=int)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    organizer = run_path(str(HERE / "study.py"))
    result = freeze(options.evidence, organizer)
    if options.mode == "decide":
        if not options.comment or options.comment <= 0:
            cli.error("Supply the registration comment number")
        result = decide(options, result, organizer)
    print(json.dumps(result, indent=2, allow_nan=False))
