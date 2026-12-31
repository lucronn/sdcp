"""Select a player on independent instructions, paired play and preserved decisions."""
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
PREVIOUS = "120f76411bd21759bc3c1fb3a3f428a9210e8ed4cce4d7dc8d00b44ece25fcf6"
DECK = "e4a71600939ff07961b1b8fd33d7431fea1dcbe1ab422416e30f4f2450d6e1f6"
HEADS = "d850903d47708463db883831f414ebe671abbb6d7581afb190170890dcca90c4"
REFERENCE = "483ef4f86119d2740ed6a522b39e84ad0e22766ab75800b7effadef1a486bd07"


def accuracy(panel):
    positive = negative = retries = 0
    for item in panel["results"]:
        replies = item["decisions"]["labelled"] + item["decisions"]["written"]
        assert len(replies) == 6
        assert item["matched"] == (replies == [item["expected"]] * 6)
        if item["expected"] == "skip":
            negative += item["matched"]
        else:
            positive += item["matched"]
        if item["expected"] == "first":
            retries += any((x.get("policy") if isinstance(x, dict) else x) == "retry" for x in replies)
    counts = panel["counts"]
    assert len(panel["results"]) == 48
    assert counts["mixed"] + counts["practice"] == positive and counts["negatives"] == negative
    assert counts["false_launch"] == 18 - negative and counts["false_retry"] == retries
    return dict(positive=positive, negative=negative, false_retries=retries)


def regressions(parent, candidate):
    lost = []
    for key in ("camera", "reference", "deck", "heads"):
        assert candidate[key] == parent[key]
    for old, new in zip(parent["results"], candidate["results"], strict=True):
        assert all(old[key] == new[key] for key in ("id", "suite", "expected"))
        if old["matched"] and not new["matched"]:
            lost.append([new["suite"], new["id"]])
    return lost


def prior_checks(root, players):
    old, new = (read(root / f"prior-{role}.json") for role in players)
    assert old["player"] == players["parent"] and new["player"] == players["candidate"]
    assert old["refused"] == new["refused"] == 90 and new["launched"] == 6
    for name in ("short-press", "round-permission"):
        a, b = old["panels"][name], new["panels"][name]
        assert a["notebook"] == old["player"] and b["notebook"] == new["player"]
        assert not regressions(a, b)
        assert accuracy(b)["positive"] > accuracy(a)["positive"]
        assert accuracy(b)["negative"] == 18 and not accuracy(b)["false_retries"]

    base, test = (read(root / f"cross-{role}.json") for role in players)
    assert base["player"] == players["parent"] and test["player"] == players["candidate"]
    assert all(base[k] == test[k] for k in ("goals", "source", "helper", "standard"))
    assert len(base["goals"]) == 18 and len(base["rows"]) == 12
    for a, b in zip(base["rows"], test["rows"], strict=True):
        assert all(a[k] == b[k] for k in ("panel", "game", "heading", "legend", "standard"))
        assert len(a["recorded"]["timed_actions"]) == len(b["recorded"]["timed_actions"]) == 18
        for before, after in zip(a["recorded"]["timed_actions"], b["recorded"]["timed_actions"], strict=True):
            if before[0] != "skip":
                assert before == after
        assert b["recorded"]["timed"] == b["standard"]["timed"]
    assert sum(sum(row["recorded"]["timed"]) for row in base["rows"]) == 54
    assert sum(sum(row["recorded"]["timed"]) for row in test["rows"]) == 130
    preserved = "round-permission/notturn"
    assert test["traces"].keys() == base["traces"].keys() and len(test["traces"]) == 5
    for name, path in test["traces"].items():
        control = base["traces"][name]
        assert path["matched_prefix"] == 299 and path["first_difference"] is None
        assert path["recorded_score"] == control["recorded_score"] > 0
        if name == preserved:
            assert control == path and path["frame12"]["proposed"][1]["hold_ms"] == 400
        else:
            assert control["matched_prefix"] == 0 and control["first_difference"]["frame"] == 4


def freeze(args, study):
    root = args.evidence
    prior = args.benchmarks / "round-entry/time-budget"
    previous = read(prior / "outcome.json", PREVIOUS)
    selected = read(args.benchmarks / "round-entry/known-grid/outcome.json", SELECTED)
    assert selected["selected"] == "candidate" and selected["notebook"] == study["PARENT"] == PARENT
    build = read(root / "build.json")
    player = build["notebook"]
    assert len(player) == 64 and bytes.fromhex(player).hex() == player
    reference = read(prior / "freeze.json", previous["freeze"])
    assert player != PARENT and player not in reference["players"].values()
    players = dict(parent=PARENT, candidate=player)
    assert previous["notebook"] == PARENT
    prior_checks(root, players)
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
    scripts = ("study.py", "decision.py", "grade.py", "canonical.py", "test_press.py", "crossed.py",
               "opening-timing.patch")
    hashes = {name: digest(HERE / name) for name in scripts}
    hashes["grid.py"] = digest(prior.parent / "known-grid/test_grid.py")
    assert hashes["grid.py"] == reference["scripts"]["grid.py"]
    hashes["history.py"] = digest(prior.parent / "round-clauses/history.py")
    reports = ("build.json", "imports.json", "checks/qualification.json", "retained.json",
               "cross-parent.json", "cross-candidate.json", "prior-parent.json", "prior-candidate.json", "grid.json")
    return dict(players=players, previous=PREVIOUS, source=study["SOURCE"], salt=study["SALT"],
                deck=DECK, heads=HEADS, games=list(study["GAMES"]), selected=SELECTED, scripts=hashes,
                reports={name: digest(root / name) for name in reports},
                thresholds=dict(positive=25, net=1, lost=0, negative=18, false_retries=0, recovered=2,
                                independent=1, losses=0, input_errors=0, sample_games=4))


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
    parent, candidate = (read(root / f"held-{role}.json") for role in lock["players"])
    for role, report in (("parent", parent), ("candidate", candidate)):
        assert report["notebook"] == lock["players"][role]
        assert report["deck"] == lock["deck"] and report["heads"] == lock["heads"]
    lost = regressions(parent, candidate)
    tests = dict(parent=accuracy(parent), candidate=accuracy(candidate))
    parent, candidate = tests["parent"], tests["candidate"]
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
    prior = args.benchmarks / "round-entry/time-budget"
    independent = sum(scores["60"][name]["parent"] == 0 and scores["60"][name]["candidate"] > 0
                      for name in plan["names"][:4])
    gates = dict(positive=candidate["positive"] >= rule["positive"],
                 net=candidate["positive"] - parent["positive"] >= rule["net"],
                 preserved=len(lost) == rule["lost"], negative=candidate["negative"] == rule["negative"],
                 retries=candidate["false_retries"] == rule["false_retries"],
                 independent=independent >= rule["independent"], recovered=final["recovered"] >= rule["recovered"],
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
    digest, read, recordings, sample_check = (
        reference[name] for name in ("digest", "read", "recordings", "sample_check"))
    organizer = run_path(str(HERE / "study.py"))
    result = freeze(options, organizer)
    if options.mode == "decide":
        result = decide(options, result, organizer)
    print(json.dumps(result, indent=2, allow_nan=False))
