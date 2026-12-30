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
PARENT = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
PREVIOUS = "b5ab493d4e79a3deb5aac0bb447e02d74e2be316c339bc48bdcbd2845cf0a35d"
CONDITIONS = "b517c2f7205e19368ec53dd7a11083cd6c6e23508e8719fa7dbec139e6ad0bfb"
OBJECTIVES = "38583bd18c2a6b013c8ebb171aa915ba966e54783ecd63921cda9b2923f90626"
CHALLENGES = "e4640fadf29bf14994b54da29eff0fceab421d06cbfef37b3b8a43dc44bab238"
REFERENCE = "483ef4f86119d2740ed6a522b39e84ad0e22766ab75800b7effadef1a486bd07"


def retiming(root, games, prior_player, player):
    old, revised = (read(root / name) for name in ("old.json", "repaired.json"))
    assert old["player"] == prior_player and revised["player"] == player
    sources = {"scoring-conditions": CONDITIONS, "score-intent": PREVIOUS}
    for report in (old, revised):
        assert report["sets"].keys() == sources.keys()
        assert report["matched"] == sum(data["matched"] for data in report["sets"].values())
        for group, data in report["sets"].items():
            assert data["source"] == sources[group] and list(data["games"]) == list(games)
            for key in ("matched", "recorded"):
                assert data[key] == sum(row[key] for row in data["games"].values())
    assert old["matched"] == 3583 and revised["matched"] == 3588
    for group, data in revised["sets"].items():
        for name, after in data["games"].items():
            before = old["sets"][group]["games"][name]
            assert before["neutral"] == after["neutral"] == after["timed"]
            assert after["matched"] == 299 and after["first_difference"] is None
            assert after["opening"]["neutral"] == after["opening"]["timed"] == before["opening"]["neutral"]
            assert after["opening"]["timed"] == ["press_key", {"key": "Space", "hold_ms": 100}]
            if group == "score-intent" and name != "descents":
                assert before["matched"] == 298 and before["first_difference"] == 4
                assert before["opening"]["timed"] == ["skip", {}]
            else:
                assert before["matched"] == 299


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
    prior = args.benchmarks / "round-entry/score-intent"
    briefs = args.benchmarks / "round-entry/scoring-conditions/briefs.py"
    previous = read(prior / "outcome.json", PREVIOUS)
    assert previous["selected"] == "parent" and previous["notebook"] == PARENT
    build = read(root / "build.json")
    player = build["notebook"]
    assert len(player) == 64 and bytes.fromhex(player).hex() == player
    reference = read(prior / "freeze.json", previous["freeze"])
    prior_player = reference["players"]["candidate"]
    assert player not in reference["players"].values()
    retiming(root, study["GAMES"], prior_player, player)
    retained_panel(root, player)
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
    scripts = ("study.py", "decision.py", "previous.py", "canonical.py", "retiming.py", "opening-timing.patch")
    hashes = {name: digest(HERE / name) for name in scripts}
    hashes["briefs.py"] = digest(briefs)
    assert hashes["briefs.py"] == reference["scripts"]["briefs.py"]
    reports = ("build.json", "imports.json", "checks/qualification.json", "retained.json",
               "dev-parent.json", "dev-candidate.json", "old.json", "repaired.json", "previous.json")
    players = dict(parent=PARENT, candidate=player)
    development = run_path(str(briefs))["development"]()
    parent, candidate = panels(root, "dev", players, development)
    assert (parent["positive"], parent["negative"]) == (1, 33)
    assert (candidate["positive"], candidate["negative"], candidate["false_retries"]) == (12, 36, 0)
    return dict(players=players, previous=PREVIOUS, source=study["SOURCE"], salt=study["SALT"],
                objectives=OBJECTIVES, challenges=CHALLENGES, games=list(study["GAMES"]),
                previous_player=prior_player, scripts=hashes,
                reports={name: digest(root / name) for name in reports},
                thresholds=dict(positive=20, net=6, lost=0, negative=24, false_retries=0, recovered=3,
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
    prior = args.benchmarks / "round-entry/score-intent"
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
