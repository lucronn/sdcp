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
PREVIOUS = "0148c334c1b03ccf13a0e15a8923b0f925d3e8a6c67bd3058bcb251f44d3c93f"
DECK = "7050fe5251ef501b875507eb5f91ae2410ddf706c1ce7502c48669e161dea184"
HEADS = "4524b36657a24deb9347d536ff993dbbaef9bb19e09d71db2adca56f7d82278a"
REFERENCE = "483ef4f86119d2740ed6a522b39e84ad0e22766ab75800b7effadef1a486bd07"


def freeze(args, study):
    root = args.evidence
    prior = args.benchmarks / "round-entry/press-meaning"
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
    for name in ("prior-parent.json", "cross-parent.json"):
        assert digest(root / name) == reference["reports"][name]
    prior_checks(root, players)
    baseline = read(prior / "held-candidate.json", previous["held"]["candidate"])
    dev = read(root / "development.json")
    assert dev["notebook"] == player and not regressions(baseline, dev)
    language = accuracy(dev)
    assert language["positive"] >= 25 and language["negative"] == 18 and language["false_retries"] == 0
    paths = read(root / "paths.json")
    assert paths["player"] == player and paths["summary"] == previous["summary"]
    assert paths["games"].keys() == previous["scores"]["60"].keys()
    assert len(paths["isolated"]) == 6
    for row in paths["isolated"]:
        assert row["actions"]["start"] == row["actions"]["jump right in"]
    for name, row in paths["games"].items():
        assert previous["scores"]["60"][name]["candidate"] == row["recorded_points"]
        if row["recorded_points"] > 0:
            assert row["matched"] == 299 and row["first_difference"] is None
    checks = root / "checks"
    qualification = read(checks / "qualification.json")
    assert qualification["parent"] == build["previous"] == BASE
    assert qualification["notebook"] == qualification["normal_rebuild"] == player
    assert qualification["agent"] == build["files"]["agent.py"]
    patch = digest(HERE / "round-clauses.patch")
    assert qualification["patch"] == build["patches"]["round-clauses.patch"] == patch
    assert qualification["changed"] == ["agent.py"] and qualification["patch_builds"] == 2
    assert qualification["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert sum(qualification["retained_road_tests"].values()) == 77
    assert qualification["language"]["candidate"]["matrix"] == 144
    both = qualification["language"]["candidate"]["both_forms"]
    assert both["first"] >= 14 and both["retry"] >= 50
    assert qualification["qualifier"] == digest(prior.parent / "round-clauses/qualify.py")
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
    scripts = ("study.py", "decision.py", "canonical.py", "development.py", "paths.py", "round-clauses.patch")
    hashes = {name: digest(HERE / name) for name in scripts}
    for name in ("grade.py", "crossed.py", "test_press.py"):
        hashes[name] = digest(prior / name)
    hashes["grid.py"] = digest(prior.parent / "known-grid/test_grid.py")
    hashes["history.py"] = digest(prior.parent / "round-clauses/history.py")
    for name in ("grade.py", "crossed.py", "test_press.py", "grid.py", "history.py"):
        assert hashes[name] == reference["scripts"][name]
    reports = ("build.json", "imports.json", "checks/qualification.json", "retained.json",
               "cross-parent.json", "cross-candidate.json", "prior-parent.json", "prior-candidate.json", "grid.json",
               "development.json", "paths.json")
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
    prior = args.benchmarks / "round-entry/press-meaning"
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
    prior = options.benchmarks / "round-entry/press-meaning"
    script = prior / "decision.py"
    assert digest(script) == "511bce1d16d5a1c4aece0eccd89fd76fdeff76dc8da37d635ff43f67e1bcfbc9"
    routine = run_path(str(script))
    prior_checks = routine["prior_checks"]
    prior_checks.__globals__["read"] = read
    accuracy, regressions = routine["accuracy"], routine["regressions"]
    organizer = run_path(str(HERE / "study.py"))
    result = freeze(options, organizer)
    if options.mode == "decide":
        result = decide(options, result, organizer)
    print(json.dumps(result, indent=2, allow_nan=False))
