"""Select a player on independent objectives, paired play and preserved decisions."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
PARENT = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
PREVIOUS = "ade7d67a248dd1e4a6e310767c15f7e71c48af33875e036d87fe205c9bb7ca2d"
OBJECTIVES = "5ddaacb485bc6b8bd1d2351a38e80300e20b9d0091de96e92be6a386baf065af"
CHALLENGES = "399f10e43e70f8969b4c8e3f2dde55044d7c4388048855e3c8f91d3d3c514bc2"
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
    prior = args.benchmarks / "round-entry/visible-turns"
    previous = read(prior / "outcome.json", PREVIOUS)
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
    history = read(root / "retained.json")
    assert history["candidate"] == player and history["control"] == PARENT
    assert history["resets"] == 31 and history["matches_fresh"] == 9568
    assert history["unchanged"] == 32 and not history["changed"]
    scripts = ("study.py", "decision.py", "briefs.py", "canonical.py", "opening-timing.patch")
    reports = ("build.json", "imports.json", "checks/qualification.json", "retained.json",
               "dev-parent.json", "dev-candidate.json")
    players = dict(parent=PARENT, candidate=player)
    development = run_path(str(HERE / "briefs.py"))["development"]()
    parent, candidate = panels(root, "dev", players, development)
    assert (parent["positive"], parent["negative"]) == (1, 33)
    assert (candidate["positive"], candidate["negative"], candidate["false_retries"]) == (12, 36, 0)
    return dict(players=players, previous=PREVIOUS, source=study["SOURCE"], salt=study["SALT"],
                objectives=OBJECTIVES, challenges=CHALLENGES, games=list(study["GAMES"]),
                scripts={name: digest(HERE / name) for name in scripts},
                reports={name: digest(root / name) for name in reports},
                thresholds=dict(positive=20, net=6, lost=0, negative=24, false_retries=0, recovered=3,
                                losses=0, input_errors=0, canonical=1794, sample_games=4))


def panels(root, kind, players, goals):
    reports = []
    for role, pin in players.items():
        report = read(root / f"{kind}-{role}.json")
        assert report["player"] == pin and len(report["forms"]) == 6
        assert report["incomplete"] == [[i, key] for i in range(6) for key in ("frames", "tool", "held", "busy")]
        retries = positive = negative = 0
        for row, goal in zip(report["results"], goals, strict=True):
            assert row == dict(goal, passed=not row["failures"], failures=row["failures"])
            positive += int(row["launch"] and row["passed"])
            negative += int(not row["launch"] and row["passed"])
            seen = set()
            for failure in row["failures"]:
                index = failure["form"]
                assert index in range(6) and index not in seen
                seen.add(index)
                expected = report["forms"][index]["expected"] if row["launch"] else dict(action=["skip", {}], policy=None)
                assert failure != dict(expected, form=index)
                retries += int(expected["policy"] != "retry" and failure["policy"] == "retry")
        assert (positive, negative, retries) == (report["positive"], report["negative"], report["false_retries"])
        reports.append(report)
    parent, candidate = reports
    for key in ("camera", "forms", "incomplete"):
        assert candidate[key] == parent[key]
    return parent, candidate


def check_actions(path, role, card, expected):
    archive = path.with_suffix(".tar.xz")
    assert digest(archive) == expected["sha256"]
    with tarfile.open(archive, "r:xz") as camera:
        data = camera.extractfile(f"{role}/turns.jsonl").read()
    assert sha256(data).hexdigest() == card["evidence"]["turns.jsonl"]
    rows = [json.loads(row) for row in data.splitlines()]
    assert [row["frame"] for row in rows] == list(range(4, 1200, 4))
    assert all(row["previous"]["ok"] for row in rows[1:])
    assert dict(Counter(row["tool"] for row in rows)) == card["calls"]


def recordings(folder, plan, summary):
    totals = Counter(attempts_with_input_errors=0)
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
            check_actions(path, role, card, arm["archive"])
            totals.update(minutes=1, steps=card["steps"], replayed=replay["matching"], receipts=card["receipts"],
                          pictures=card["pictures"], invalid_attempts=len(report["invalid"]))
            for number, failure in enumerate(report["invalid"], 1):
                assert failure["attempt"] == number and failure["role"] == role
                clock = failure.get("clock", {})
                errors = any(clock.get(k) for k in ("agent_errors", "refused", "dropped"))
                totals["attempts_with_input_errors"] += int(errors)
    assert dict(totals) == summary["totals"]
    return dict(totals)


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
        previous = read(prior / "outcome.json", lock["previous"])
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
    config = SimpleNamespace(benchmarks=args.benchmarks, out=root, comment=args.comment, pins=lock["players"])
    plan = study["registration"](config, read)
    summary = read(root / "summary.json")
    assert read(root / "registration.json", summary["registration"]) == plan
    assert summary["players"] == lock["players"] and summary["freeze"] == plan["freeze"]
    assert summary["games"].keys() == plan["games"].keys()
    goals = read(root / "objectives.json", lock["objectives"])
    assert len(goals) == 48 and sum(row["launch"] for row in goals) == 24
    parent, candidate = panels(root, "held", lock["players"], goals)
    lost = [a["id"] for a, b in zip(parent["results"], candidate["results"], strict=True)
            if a["launch"] and a["passed"] and not b["passed"]]
    tests = {role: {k: row[k] for k in ("positive", "negative", "false_retries")}
             for role, row in (("parent", parent), ("candidate", candidate))}
    totals = recordings(root, plan, summary)
    assert totals["minutes"] == 12 and totals["steps"] == totals["replayed"] == 3588
    assert totals["receipts"] == 3576 and totals["pictures"] == 14352
    canonical = read(root / "canonical.json")
    assert canonical["player"] == lock["players"]["candidate"]
    assert canonical["summary"] == digest(root / "summary.json")
    assert canonical["games"].keys() == summary["games"].keys()
    matches = 0
    for row in canonical["games"].values():
        assert 0 <= row["matched"] <= 299 and (row["first_difference"] is None) == (row["matched"] == 299)
        matches += row["matched"]
    assert canonical["passed"] == (matches == 1794)

    scores, results = {}, {}
    for cutoff in ("30", "60"):
        scores[cutoff] = {}
        counts = Counter(wins=0, losses=0, ties=0, recovered=0, lost=0)
        for name, game in summary["games"].items():
            points = {role: arm["points"][cutoff] for role, arm in game["live"].items()}
            scores[cutoff][name] = points
            delta = points["candidate"] - points["parent"]
            assert delta == game["candidate_minus_parent"][cutoff]
            counts["wins" if delta > 0 else "losses" if delta < 0 else "ties"] += 1
            counts["recovered"] += int(points["parent"] == 0 and points["candidate"] > 0)
            counts["lost"] += int(points["parent"] > 0 and points["candidate"] == 0)
        results[cutoff] = dict(counts)
    final = results["60"]
    assert {k: final[k] for k in ("wins", "losses", "ties")} == summary["outcomes"]
    assert final["lost"] == summary["positive_to_zero"]
    prior = args.benchmarks / "round-entry/visible-turns"
    gates = dict(positive=candidate["positive"] >= rule["positive"],
                 net=candidate["positive"] - parent["positive"] >= rule["net"],
                 preserved=len(lost) == rule["lost"], negative=candidate["negative"] == rule["negative"],
                 retries=candidate["false_retries"] == rule["false_retries"],
                 canonical=matches == rule["canonical"], recovered=final["recovered"] >= rule["recovered"],
                 losses=final["losses"] == rule["losses"],
                 inputs=totals["attempts_with_input_errors"] == rule["input_errors"],
                 sample=sample_check(args, lock, prior))
    selected = "candidate" if all(gates.values()) else "parent"
    return dict(freeze=plan["freeze"], comment=args.comment, summary=canonical["summary"],
                held={role: digest(root / f"held-{role}.json") for role in lock["players"]},
                canonical=digest(root / "canonical.json"), sample=digest(root / "sample.json"),
                estimate=digest(root / "estimate.json"), tests=tests, lost=lost, matches=matches,
                scores=scores, results=results, totals=totals, gates=gates, selected=selected,
                notebook=lock["players"][selected])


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
