"""Select on paired, replayed games against revision 66."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
PREVIOUS = "bed9a730652664cfd94cfa0d3017e6304c6cbab6798b720f5164b2f1d1f10a19"
CHECKS = "483ef4f86119d2740ed6a522b39e84ad0e22766ab75800b7effadef1a486bd07"


def release(root, players):
    checks = root / "checks"
    report = read(checks / "qualification.json")
    build = read(root / "build.json")
    assert report["notebook"] == report["normal_rebuild"] == build["notebook"] == players["candidate"]
    assert report["parent"] == build["previous"] == "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
    assert report["agent"] == build["files"]["agent.py"]
    assert report["patch"] == build["patches"]["opening-timing.patch"] == digest(HERE / "opening-timing.patch")
    assert report["patch_builds"] == 2 and report["changed"] == ["agent.py"]
    assert report["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert sum(report["retained_road_tests"].values()) == 77
    assert report["language"]["candidate"]["matrix"] == 144
    assert not read(root / "imports.json")["errors"]
    assert len(report["reports"]) == 24
    for name, pin in report["reports"].items():
        assert digest(checks / name) == pin
    commands = checks / "commands.jsonl"
    assert digest(commands) == report["commands"]
    runs = [json.loads(line) for line in commands.read_bytes().splitlines()]
    assert len(runs) == 27 and all(run["exit"] == 0 for run in runs)
    guard, turn = read(root / "grid.json"), read(root / "turn.json")
    assert guard["agent"] == turn["agent"] == report["agent"]
    assert guard["tests"] == len(set(guard["names"])) == 46 and turn["tests"] == 7


def retained(root, prior, players, study):
    game = study["GAME"]
    previous = read(prior / "outcome.json", PREVIOUS)
    assert previous["notebook"] == players["parent"] and previous["selected"] == "candidate"
    lock = read(prior / "freeze.json", previous["freeze"])
    original = read(prior / "retained.json", lock["reports"]["retained.json"])
    history = read(root / "retained.json")
    assert history["candidate"] == players["candidate"]
    assert history["resets"] == 31 and history["matches_fresh"] == 9568
    assert len(history["games"]) == 32 and history["games"].keys() == original["games"].keys()
    for name, row in history["games"].items():
        if name != game:
            assert row == original["games"][name]
    before, after = read(root / "before.json"), read(root / "after.json")
    assert before["player"] == players["parent"] and after["player"] == players["candidate"]
    assert before["previous"] == after["previous"] == PREVIOUS
    assert before["study"] == after["study"] == study["STUDY"]
    assert list(before["games"]) == [name for name in lock["games"] if name != game]
    assert len(before["games"]) == 5 and before["games"] == after["games"]
    for old in list(before["games"].values()) + list(before["boards"].values()):
        assert old["requests"] == old["matched_prefix"] == 299 and old["first"] is None
    assert list(before["boards"]) == list(after["boards"]) == list(study["RETAINED"].values())
    for label, draw in study["RETAINED"].items():
        change = after["boards"][draw]
        recovery = change["recovery"]
        assert change["requests"] == 299
        assert recovery["kind"] == ("junction" if label == "junction" else "sparse")
        first = change["first"]
        assert first["frame"] == 4 * (change["matched_prefix"] + 1)
        assert first["frame"] >= recovery["frame"] and first["previous"] != first["current"]
        assert len(first["guards"]) == 6 and all(action == ["skip", {}] for action in first["guards"].values())


def freeze(args, study):
    root = args.evidence
    rounds = args.benchmarks / "round-entry"
    players = dict(parent=study["PARENT"], candidate=read(root / "build.json")["notebook"])
    assert len(set(players.values())) == 2
    release(root, players)
    retained(root, rounds / "opening-player", players, study)
    scripts = {name: digest(HERE / name) for name in (
        "opening-timing.patch", "test_grid.py", "trace.py", "study.py", "decision.py")}
    for name in ("opening-timing/qualify.py", "round-clauses/history.py", "tap-response/test_turn.py"):
        scripts[name] = digest(rounds / name)
    reports = ("checks/qualification.json", "build.json", "imports.json", "grid.json", "turn.json",
               "before.json", "after.json", "retained.json")
    return dict(players=players, previous=PREVIOUS, study=study["STUDY"], source=study["SOURCE"], salt=study["SALT"],
                draws=list(study["DRAWS"]), game=study["GAME"], scripts=scripts,
                reports={name: digest(root / name) for name in reports},
                thresholds=dict(second_peak=True, retained_wins=1, fresh_wins=1, losses=0, input_errors=0, sample_games=4))


def decide(args, study, lock, helpers):
    root = args.evidence
    assert read(root / "freeze.json") == lock
    totals = Counter()
    pairs = {}
    peaks = {}
    game = lock["game"]
    for draw in lock["draws"]:
        folder = root / draw
        config = SimpleNamespace(benchmarks=args.benchmarks, evidence=root, draw=draw,
                                 comment=args.comment, pins=lock["players"])
        plan = study["registration"](config, read)
        summary = read(folder / "summary.json")
        assert read(folder / "registration.json", summary["registration"]) == plan
        assert summary["players"] == lock["players"] and summary["freeze"] == plan["freeze"]
        assert list(summary["games"]) == [game]
        totals.update(helpers["recordings"](folder, plan, summary))
        both = summary["games"][game]
        arms = both["live"]
        scores = {role: arm["points"] for role, arm in arms.items()}
        for cutoff in ("30", "60"):
            assert both["candidate_minus_parent"][cutoff] == scores["candidate"][cutoff] - scores["parent"][cutoff]
        if draw in ("clear1", "clear4"):
            report = read(folder / "episodes" / game / "candidate.json", arms["candidate"]["report"])
            records = report["recorded"]["scores"]["60"]["records"]
            positives = [row for row in records if row["points"] > 0]
            assert all(a["frame"] < b["frame"] and a["points"] < b["points"]
                       for a, b in zip(positives, positives[1:]))
            peaks[draw] = positives
        pairs[draw] = dict(seed=both["seed"], summary=digest(folder / "summary.json"), scores=scores,
                           difference=both["candidate_minus_parent"], comparison=both["comparison"],
                           presses={role: arm["calls"].get("press_key", 0) for role, arm in arms.items()})
    assert len({row["seed"] for row in pairs.values()}) == len(pairs) == 7
    assert totals["minutes"] == 14 and totals["steps"] == totals["replayed"] == 4186
    assert totals["receipts"] == 4172 and totals["pictures"] == 16744
    gains = {name: row["difference"]["60"] for name, row in pairs.items()}
    known = [gain for name, gain in gains.items() if name in study["RETAINED"]]
    fresh = [gain for name, gain in gains.items() if name not in study["RETAINED"]]
    assert len(known) == 3 and len(fresh) == 4
    retained_wins = sum(gain > 0 for gain in known)
    fresh_wins = sum(gain > 0 for gain in fresh)
    losses = sum(gain < 0 for gain in gains.values())
    thresholds = lock["thresholds"]
    prior = args.benchmarks / "round-entry/opening-player"
    gates = dict(second_peak=any(len(rows) > 1 for rows in peaks.values()) == thresholds["second_peak"],
                 retained=retained_wins >= thresholds["retained_wins"],
                 fresh=fresh_wins >= thresholds["fresh_wins"], losses=losses == thresholds["losses"],
                 inputs=totals["attempts_with_input_errors"] == thresholds["input_errors"],
                 sample=helpers["sample_check"](args, lock, prior))
    selected = "candidate" if all(gates.values()) else "parent"
    return dict(freeze=digest(root / "freeze.json"), comment=args.comment, pairs=pairs, totals=dict(totals),
                peaks=peaks, retained_wins=retained_wins, fresh_wins=fresh_wins, losses=losses,
                sample=digest(root / "sample.json"),
                estimate=digest(root / "estimate.json"), gates=gates, selected=selected,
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
    path = options.benchmarks / "round-entry/scoring-conditions/decision.py"
    assert sha256(path.read_bytes()).hexdigest() == CHECKS
    shared = run_path(str(path))
    read, digest = shared["read"], shared["digest"]
    organizer = run_path(str(HERE / "study.py"))
    result = freeze(options, organizer)
    if options.mode == "decide":
        result = decide(options, organizer, result, shared)
    print(json.dumps(result, indent=2, allow_nan=False))
