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
PREVIOUS = "b517c2f7205e19368ec53dd7a11083cd6c6e23508e8719fa7dbec139e6ad0bfb"
OBJECTIVES = "5ddaacb485bc6b8bd1d2351a38e80300e20b9d0091de96e92be6a386baf065af"
CHALLENGES = "04f1867c20491a1686a7674030db733297c5d4acb26f869c270ce571c68b0b71"
INTENT = "6521aa1eb3aac87b2b0b4083d0e017cd3608f45beff3fd310c00e2664d2a510f"
REFERENCE = "483ef4f86119d2740ed6a522b39e84ad0e22766ab75800b7effadef1a486bd07"


def retiming(root, games, prior_player, player):
    old, revised = (read(root / name) for name in ("old.json", "repaired.json"))
    assert old["player"] == prior_player and revised["player"] == player
    for report in (old, revised):
        assert report["source"] == PREVIOUS and list(report["games"]) == list(games)
        for key in ("matched", "recorded"):
            assert report[key] == sum(row[key] for row in report["games"].values())
    assert old["matched"] == revised["recorded"] == 1748
    assert old["recorded"] == revised["matched"] == 1794
    for name, after in revised["games"].items():
        before = old["games"][name]
        assert before["recorded"] == after["matched"] == 299
        assert before["neutral"] == after["neutral"] == after["timed"]
        assert before["matched"] == after["recorded"]
        assert after["first_difference"] is None and after["first"] is None
        assert before["frame12"]["neutral"] == after["frame12"]["timed"] == after["frame12"]["neutral"]
    thrust = old["games"]["descents"]
    assert thrust["first_difference"] == 12 and thrust["matched"] == 253
    assert thrust["frame12"] == thrust["first"]
    assert [thrust["first"][k][1]["hold_ms"] for k in ("neutral", "timed")] == [100, 1300]


def freeze(args, study):
    root = args.evidence
    prior = args.benchmarks / "round-entry/scoring-conditions"
    previous = read(prior / "outcome.json", PREVIOUS)
    assert previous["selected"] == "parent" and previous["notebook"] == PARENT
    build = read(root / "build.json")
    player = build["notebook"]
    assert len(player) == 64 and bytes.fromhex(player).hex() == player
    reference = read(prior / "freeze.json", previous["freeze"])
    prior_player = reference["players"]["candidate"]
    assert player not in reference["players"].values()
    retiming(root, study["GAMES"], prior_player, player)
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
    scripts = ("study.py", "decision.py", "intent.py", "canonical.py", "retiming.py", "opening-timing.patch")
    hashes = {name: digest(HERE / name) for name in scripts}
    hashes["briefs.py"] = digest(prior / "briefs.py")
    assert hashes["briefs.py"] == reference["scripts"]["briefs.py"]
    reports = ("build.json", "imports.json", "checks/qualification.json", "retained.json",
               "dev-parent.json", "dev-candidate.json", "old.json", "repaired.json")
    players = dict(parent=PARENT, candidate=player)
    development = run_path(str(prior / "briefs.py"))["development"]()
    parent, candidate = panels(root, "dev", players, development)
    assert (parent["positive"], parent["negative"]) == (1, 33)
    assert (candidate["positive"], candidate["negative"], candidate["false_retries"]) == (12, 36, 0)
    return dict(players=players, previous=PREVIOUS, source=study["SOURCE"], salt=study["SALT"],
                objectives=OBJECTIVES, challenges=CHALLENGES, games=list(study["GAMES"]),
                previous_player=prior_player, intent=INTENT, scripts=hashes,
                reports={name: digest(root / name) for name in reports},
                thresholds=dict(directions=20, ordinary=20, incorrect=0, positive=22, net=6, lost=0, negative=24, false_retries=0, recovered=3,
                                losses=0, input_errors=0, canonical=1794, sample_games=4))


def directions(root, lock, camera):
    goals = read(root / "intent.json", lock["intent"])
    grade = run_path(str(HERE / "intent.py"))["grade"]
    controls = None
    counts = {}
    for role, pin in (("previous", lock["previous_player"]), ("candidate", lock["players"]["candidate"])):
        report = read(root / f"intent-{role}.json")
        assert report["player"] == pin and report["objectives"] == lock["intent"]
        assert report["camera"] == camera
        if controls is None:
            controls = report["controls"]
        assert controls == report["controls"] and "[Hold] Thrust up" in controls
        counts[role] = grade(goals, report["results"])
        assert counts[role] == report["counts"]
    return counts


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
    prior = args.benchmarks / "round-entry/scoring-conditions"
    previous = read(prior / "outcome.json", PREVIOUS)
    earlier = read(prior / "held-candidate.json", previous["held"]["candidate"])
    assert earlier["forms"] == candidate["forms"] and earlier["camera"] == candidate["camera"]
    assert digest(root / "held-parent.json") == previous["held"]["parent"]
    counts = directions(root, lock, candidate["camera"])
    direction = counts["candidate"]
    lost = [a["id"] for a, b in zip(earlier["results"], candidate["results"], strict=True)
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
    gates = dict(direction=direction["positive"] >= rule["directions"],
                 ordinary=direction["ordinary"] >= rule["ordinary"],
                 incorrect=direction["incorrect"] == rule["incorrect"],
                 positive=candidate["positive"] >= rule["positive"],
                 net=candidate["positive"] - parent["positive"] >= rule["net"],
                 preserved=len(lost) == rule["lost"], negative=candidate["negative"] == rule["negative"],
                 retries=candidate["false_retries"] == rule["false_retries"],
                 canonical=matches == rule["canonical"], recovered=final["recovered"] >= rule["recovered"],
                 losses=final["losses"] == rule["losses"],
                 inputs=totals["attempts_with_input_errors"] == rule["input_errors"],
                 sample=sample_check(args, lock, prior))
    selected = "candidate" if all(gates.values()) else "parent"
    return dict(freeze=plan["freeze"], comment=args.comment, summary=canonical["summary"],
                direction_reports={role: digest(root / f"intent-{role}.json") for role in counts},
                directions=counts,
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
