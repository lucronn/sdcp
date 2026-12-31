"""Select a player on independent objectives, paired play and preserved decisions."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
PARENT = "3d481bc60b7346b86893efe7fe0cc6cc2a48672b37d9093b6f3c8d084257c997"
SELECTED = "24d765d4f4b78f1ac17f31f8148ddc6cc775785e7309508a469236c6a0ea3402"
BASE = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
PREVIOUS = "250a110b65a4cd1bfe6af57db55428801dac576dd2290d0905a023bf3feb0130"
OBJECTIVES = "07da96aa5a840d40f1f608ab267ac9530091f1cd2a09681ce01d1b7b5f64b3bb"
CHALLENGES = "05ed952d9b58a94ec92622352927dd1d27032fb14e268856c319794dc85c38df"
REFERENCE = "483ef4f86119d2740ed6a522b39e84ad0e22766ab75800b7effadef1a486bd07"


def prior_checks(root, prior, reference, players):
    goals = read(prior / "objectives.json", reference["objectives"])
    old, new = panels(root, "prior", players, goals)
    assert (old["positive"], old["negative"], old["false_retries"]) == (13, 24, 0)
    assert [item["id"] for item in old["results"] if not item["passed"]] == [6, 8, 16, 22, 28, 29, 31, 32, 34, 40, 42]
    assert (new["positive"], new["negative"], new["false_retries"]) == (24, 24, 0)
    earlier = read(root / "earlier.json")
    original = read(prior / "prior-candidate.json", reference["reports"]["prior-candidate.json"])
    assert earlier == dict(original, player=players["candidate"])
    older = read(prior / "earlier.json", reference["reports"]["earlier.json"])
    assert read(root / "old-panel.json") == dict(older, player=players["candidate"])
    budget = read(root / "budget.json")
    assert budget == dict(player=players["candidate"], directions=24, conflicts=144, openings=6)
    baseline = read(root / "clock-parent.json")
    assert baseline == dict(player=players["parent"], positive=0, negative=48, incomplete=24,
                            missed=[10, 22, 28], layouts=6)
    guard = read(root / "clock.json")
    assert guard["player"] == players["candidate"] and guard["layouts"] == 6
    assert guard["positive"] == 18 and guard["negative"] == 48
    assert guard["incomplete"] == 24 and not guard["missed"]


def retained_panel(root, player):
    result = read(root / "previous.json")
    assert result["player"] == player and result["passed"] is True
    assert result["positive"] >= 22 and result["negative"] == 24 and not result["lost"]
    assert result["incomplete"] == 24 and result["false_retries"] == 0
    directions = result["directions"]
    assert directions["positive"] >= 20 and directions["ordinary"] >= 21
    assert directions["incorrect"] == 0 and not result["lost_directions"]


def freeze(args, study):
    root = args.evidence
    prior = args.benchmarks / "round-entry/round-clock"
    briefs = args.benchmarks / "round-entry/scoring-conditions/briefs.py"
    previous = read(prior / "outcome.json", PREVIOUS)
    selected = read(args.benchmarks / "round-entry/known-grid/outcome.json", SELECTED)
    assert selected["selected"] == "candidate" and selected["notebook"] == study["PARENT"] == PARENT
    build = read(root / "build.json")
    player = build["notebook"]
    assert len(player) == 64 and bytes.fromhex(player).hex() == player
    reference = read(prior / "freeze.json", previous["freeze"])
    assert player != PARENT and player not in reference["players"].values()
    players = dict(parent=PARENT, candidate=player)
    prior_checks(root, prior, reference, players)
    retained_panel(root, player)
    checks = root / "checks"
    qualification = read(checks / "qualification.json")
    assert qualification["parent"] == build["previous"] == BASE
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
    assert history["candidate"] == player and history["control"] == BASE
    assert history["resets"] == 31 and history["matches_fresh"] == 9568
    assert history["unchanged"] == 32 and not history["changed"]
    grid = read(root / "grid.json")
    assert grid["tests"] == 46 and grid["agent"] == qualification["agent"]
    scripts = ("study.py", "decision.py", "recheck.py", "canonical.py", "test_budget.py", "opening-timing.patch")
    hashes = {name: digest(HERE / name) for name in scripts}
    hashes["test_clock.py"] = digest(prior / "test_clock.py")
    assert hashes["test_clock.py"] == reference["scripts"]["test_clock.py"]
    hashes["old-panel.py"] = digest(prior.parent / "opening-player/recheck.py")
    assert hashes["old-panel.py"] == reference["scripts"]["earlier.py"]
    hashes["previous.py"] = digest(prior.parent / "round-modifiers/previous.py")
    hashes["earlier.py"] = digest(prior / "recheck.py")
    hashes["grid.py"] = digest(prior.parent / "known-grid/test_grid.py")
    assert hashes["earlier.py"] == reference["scripts"]["recheck.py"]
    assert hashes["previous.py"] == reference["scripts"]["previous.py"]
    hashes["briefs.py"] = digest(briefs)
    assert hashes["briefs.py"] == reference["scripts"]["briefs.py"]
    reports = ("build.json", "imports.json", "checks/qualification.json", "retained.json",
               "dev-parent.json", "dev-candidate.json", "prior-parent.json", "prior-candidate.json",
               "earlier.json", "old-panel.json", "budget.json", "previous.json", "grid.json", "clock-parent.json", "clock.json")
    development = run_path(str(briefs))["development"]()
    parent, candidate = panels(root, "dev", players, development)
    assert (parent["positive"], parent["negative"], parent["false_retries"]) == (12, 36, 0)
    assert (candidate["positive"], candidate["negative"], candidate["false_retries"]) == (12, 36, 0)
    return dict(players=players, previous=PREVIOUS, source=study["SOURCE"], salt=study["SALT"],
                objectives=OBJECTIVES, challenges=CHALLENGES, games=list(study["GAMES"]),
                selected=SELECTED, scripts=hashes,
                reports={name: digest(root / name) for name in reports},
                thresholds=dict(positive=20, net=4, lost=0, negative=24, false_retries=0, recovered=3,
                                losses=0, input_errors=0, canonical=1794, sample_games=4))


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
    prior = args.benchmarks / "round-entry/round-clock"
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
    helpers = options.benchmarks / "round-entry/scoring-conditions/decision.py"
    assert sha256(helpers.read_bytes()).hexdigest() == REFERENCE
    reference = run_path(str(helpers))
    digest, read, panels, recordings, sample_check = (
        reference[name] for name in ("digest", "read", "panels", "recordings", "sample_check"))
    organizer = run_path(str(HERE / "study.py"))
    result = freeze(options, organizer)
    if options.mode == "decide":
        result = decide(options, result, organizer)
    print(json.dumps(result, indent=2, allow_nan=False))
