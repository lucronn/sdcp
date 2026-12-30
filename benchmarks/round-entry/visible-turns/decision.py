"""Freeze a visual steering test and select a player from the verified one-minute runs."""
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
RHYTHM = "b0e7d64b5d5a5542a5c65bd324c81a5525d34b2436d3981d7cd0a569c446957a"
CALIBRATION = {
    "score.py": "7a95dbb3e31753889e3c37a2937eb19b9b8304498dff20856d651284b4b5496b",
    "measurements.py": "05c9b061b23a31ce5d05e99be06a342a173522409e49ac1265437950cfd85125",
    "splits.py": "6b4f64b4dbd0c8a4602bee91b3f1ddb9c0e5a4792a2bb3dc88d3e3204f99bc7d",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path, pin=None):
    data = path.read_bytes()
    if pin is not None:
        assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def freeze(args, study):
    root = args.evidence
    prior = args.benchmarks / "round-entry/steering-return"
    previous = read(prior / "outcome.json", study["SOURCE"])
    assert previous["selected"] == "parent" and previous["notebook"] == PARENT
    build = read(root / "build.json")
    player = build["notebook"]
    assert len(player) == 64 and bytes.fromhex(player).hex() == player
    assert player not in read(prior / "freeze.json", previous["freeze"])["players"].values()
    checks = root / "checks"
    qualification = read(checks / "qualification.json")
    assert qualification["parent"] == PARENT
    assert qualification["notebook"] == qualification["normal_rebuild"] == player
    assert qualification["agent"] == build["files"]["agent.py"]
    patch = digest(HERE / "opening-timing.patch")
    assert qualification["patch"] == build["patches"]["opening-timing.patch"] == patch
    assert qualification["changed"] == ["agent.py"] and qualification["patch_builds"] == 2
    assert qualification["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert sum(qualification["retained_road_tests"].values()) == 77
    assert qualification["language"]["candidate"]["matrix"] == 144
    assert len(qualification["reports"]) == 24
    for name, pin in qualification["reports"].items():
        assert digest(checks / name) == pin, name
    commands = checks / "commands.jsonl"
    assert digest(commands) == qualification["commands"]
    runs = [json.loads(line) for line in commands.read_bytes().splitlines()]
    assert len(runs) == 27 and all(row["exit"] == 0 for row in runs)
    assert not read(root / "imports.json")["errors"]
    replay = read(root / "replay.json")
    assert replay["player"] == player and replay["passed"] is True
    history = read(root / "retained.json")
    assert history["candidate"] == player and history["control"] == PARENT
    assert history["resets"] == 31 and history["matches_fresh"] == 9568
    assert set(history["changed"]) <= set(study["GAMES"])
    travel = read(root / "travel.json")
    assert travel["player"] == player and travel["reference"] == study["SOURCE"]
    scripts = ("study.py", "decision.py", "replay.py", "travel.py", "opening-timing.patch")
    reports = ("build.json", "imports.json", "checks/qualification.json", "replay.json", "retained.json", "travel.json")
    return dict(players=dict(parent=PARENT, candidate=player), source=study["SOURCE"], salt=study["SALT"],
                scripts={name: digest(HERE / name) for name in scripts},
                reports={name: digest(root / name) for name in reports},
                cohorts=[*study["KNOWN"], *study["FRESH"]], games=list(study["GAMES"]),
                thresholds=dict(distinct_replies=["known-1", "known-2"], recovered_zeroes=2,
                                margin=2, adaptive_notturn_wins=1, positive_to_zero=0,
                                input_errors=0, sample_games=4))


def recordings(folder, plan, summary, sequence):
    """Count each new camera once. The archived comparisons add no minutes."""
    totals = Counter(attempts_with_input_errors=0)
    candidate = {}
    for name, case in plan["games"].items():
        game = summary["games"][name]
        assert game["order"] == case["order"] and set(game["live"]) == set(case["order"])
        assert game["seed"] == case["seed"] and game["seconds"] == case["seconds"] == 60
        for role, arm in game["live"].items():
            path = folder / "episodes" / name / f"{role}.json"
            report = read(path, arm["report"])
            assert report["game"] == name and report["role"] == role and report["order"] == case["order"]
            assert report["archive"] == arm["archive"] and report["invalid"] == arm["invalid"]
            card, replay = report["recorded"], report["replay"]
            assert report["notebook"] == card["notebook"] == replay["notebook"] == plan["players"][role]
            assert card["seed"] == report["seed"] == case["seed"] and report["seconds"] == 60
            assert card["steps"] == arm["steps"] == replay["matching"] == 299
            assert card["receipts"] == arm["receipts"] == 298 and card["pictures"] == 1196
            assert card["ordered_requests"] == replay["ordered_requests"]
            assert card["calls"] == arm["calls"] and card["first_action"] == arm["first_action"]
            assert arm["points"] == {cutoff: card["scores"][cutoff]["points"] for cutoff in ("30", "60")}
            # Hash the actual tool and parameter sequence, independent of the board's pictures.
            actions, _ = sequence(folder, summary, name, role)
            if role == "candidate":
                candidate[name] = actions
            totals.update(minutes=1, steps=card["steps"], replayed=replay["matching"], receipts=card["receipts"],
                          pictures=card["pictures"], invalid_attempts=len(report["invalid"]))
            for number, failure in enumerate(report["invalid"], 1):
                assert failure["attempt"] == number and failure["role"] == role
                clock = failure.get("clock", {})
                errors = any(clock.get(k) for k in ("agent_errors", "refused", "dropped"))
                totals["attempts_with_input_errors"] += int(errors)
    assert dict(totals) == summary["totals"]
    return candidate


def sample_check(args, lock, prior):
    sample = read(args.evidence / "sample.json")
    run = sample["runs"]["challenger"]
    estimate = read(args.evidence / "estimate.json")
    assert run["notebook"] == estimate["candidate"]["notebook"] == lock["players"]["candidate"]
    assert estimate["candidate"]["source_sha256"] == [run["practice_sha256"]]
    rows = run["relay_ms"]
    clean = (sample["passed"] is True and run["input_timeouts"] == 0
             and len(rows) == lock["thresholds"]["sample_games"] and rows.keys() == sample["comparison"].keys()
             and all(row["count"] == 149 and row["receipts"] == 148 for row in rows.values()))
    if clean:
        # Use the two public anchors at registration, even if more submissions arrive later.
        previous = read(prior / "outcome.json", lock["source"])
        reference = read(prior / "estimate.json", previous["estimate"])
        calibration = args.benchmarks / "public-calibration"
        for name, pin in CALIBRATION.items():
            assert digest(calibration / name) == pin, name
        scorer = run_path(str(calibration / "score.py"))
        assert estimate == scorer["estimate"](sample, reference["anchors"], reference["rules"])
    return clean


def decide(args, lock, study):
    root = args.evidence
    rule = lock["thresholds"]
    assert read(root / "freeze.json") == lock
    prior = args.benchmarks / "round-entry/steering-return"
    assert digest(prior / "rhythm.py") == RHYTHM
    sequence = run_path(str(prior / "rhythm.py"))["sequence"]
    interventions, visual_reports = {}, {}
    totals, fresh, seeds = Counter(), Counter(), set()
    known, scores, summaries, replies = {}, {}, {}, {}
    for cohort in lock["cohorts"]:
        folder = root / cohort
        summary = read(folder / "summary.json")
        summaries[cohort] = digest(folder / "summary.json")
        plan = read(folder / "registration.json", summary["registration"])
        config = SimpleNamespace(evidence=root, cohort=cohort, benchmarks=args.benchmarks,
                                 comment=args.comment, pins=lock["players"])
        assert plan == study["registration"](config, read)
        assert summary["players"] == plan["players"] and summary["freeze"] == plan["freeze"]
        visual = read(folder / "visual.json")
        assert visual["player"] == lock["players"]["candidate"]
        assert visual["registration"] == summary["registration"]
        assert visual["summary"] == summaries[cohort]
        counts = visual["games"]
        for game, count in counts.items():
            rows = visual["events"][game]
            assert len(rows) == count and visual["replayed"][game] == 299
            assert len({row["frame"] for row in rows}) == count
            for row in rows:
                assert row["frame"] in range(4, 1200, 4) and row["reply"] != row["baseline"]
        interventions[cohort] = counts
        visual_reports[cohort] = digest(folder / "visual.json")
        assert summary["games"].keys() == plan["games"].keys() == counts.keys()
        assert all(type(n) is int and 0 <= n <= 299 for n in counts.values())
        seeds.update(case["seed"] for case in plan["games"].values())
        actions = recordings(folder, plan, summary, sequence)
        totals.update(summary["totals"])
        if cohort in study["KNOWN"]:
            game = summary["games"]["notturn"]
            assert game["archived"] == study["archived"](config, read)
            known[cohort] = {role: row["60"] for role, row in game["archived"].items()}
            known[cohort]["candidate"] = game["live"]["candidate"]["points"]["60"]
            replies[cohort] = actions["notturn"]["replies"]
            continue

        scores[cohort] = {}
        results = Counter(wins=0, losses=0, ties=0)
        lost = 0
        for name, game in summary["games"].items():
            points = {role: arm["points"]["60"] for role, arm in game["live"].items()}
            scores[cohort][name] = points
            delta = points["candidate"] - points["parent"]
            assert delta == game["candidate_minus_parent"]["60"]
            results["wins" if delta > 0 else "losses" if delta < 0 else "ties"] += 1
            lost += int(points["parent"] > 0 and points["candidate"] == 0)
            if name == "notturn":
                # The picture on the delivery tick still precedes the new input.
                peak = actions[name]["peak_frame"]
                before_peak = any(row["frame"] + 4 < peak for row in visual["events"][name])
                fresh["adaptive_notturn_wins"] += int(delta > 0 and before_peak)
        assert dict(results) == summary["outcomes"] and lost == summary["positive_to_zero"]
        fresh.update(results)
        fresh["positive_to_zero"] += lost

    assert len(seeds) == 10 and totals["minutes"] == 16
    assert totals["steps"] == totals["replayed"] == 4784
    assert totals["receipts"] == 4768 and totals["pictures"] == 19136
    recovered = sum(row["r58"] == 0 and row["candidate"] > 0 for row in known.values())
    lost_known = sum(row["r50"] > 0 and row["candidate"] == 0 for row in known.values())
    left, right = rule["distinct_replies"]
    gates = dict(distinct_replies=replies[left] != replies[right],
                 recovered_zeroes=recovered == rule["recovered_zeroes"],
                 sample=sample_check(args, lock, prior),
                 inputs=totals["attempts_with_input_errors"] == rule["input_errors"],
                 margin=fresh["wins"] - fresh["losses"] >= rule["margin"],
                 adaptive_win=fresh["adaptive_notturn_wins"] >= rule["adaptive_notturn_wins"],
                 retained_points=lost_known + fresh["positive_to_zero"] == rule["positive_to_zero"])
    selected = "candidate" if all(gates.values()) else "parent"
    return dict(freeze=digest(root / "freeze.json"), comment=args.comment, summaries=summaries,
                interventions=interventions, visual_reports=visual_reports, sample=digest(root / "sample.json"),
                estimate=digest(root / "estimate.json"), known=known, known_replies=replies,
                recovered_zeroes=recovered, known_positive_to_zero=lost_known, scores=scores,
                fresh=dict(fresh), totals=dict(totals), gates=gates,
                selected=selected, notebook=lock["players"][selected])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("mode", choices=("freeze", "decide"))
    for key in ("benchmarks", "evidence"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("--comment", type=int)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if options.mode == "decide" and (not options.comment or options.comment <= 0):
        cli.error("Supply the registration comment number")
    organizer = run_path(str(HERE / "study.py"))
    result = freeze(options, organizer)
    if options.mode == "decide":
        result = decide(options, result, organizer)
    print(json.dumps(result, indent=2, allow_nan=False))
