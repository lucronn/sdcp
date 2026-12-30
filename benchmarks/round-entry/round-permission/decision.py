"""Register the installed player and evaluate shared round permissions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
HEADS = "0efba02bcc50758d095f1837045f38db1bc6f18a2aaac8930c0ad839c4b050d7"
DECK = "37336cd75fb2eb19451c97d4ff59a2c3ecb2d8b3f6a9beb77c20e61cda3c9696"
CHECKS = "3f2e2a84af759327937871f8fabd1103e93965220ad59dfe162e9d99ca173fb2"
REPLAY = "67c974d28caa2f6bd4bc14948349a0c79a09be6d79af5f8a559781bffa7d3de8"
FAMILIAR = {"twhols": 5, "notturn": 2}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path, pin=None):
    data = path.read_bytes()
    if pin:
        assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def freeze(root, rounds, press, previous):
    # The two independent files are opaque until registration is public.
    assert digest(root / "heads.json") == HEADS and digest(root / "deck.json") == DECK
    press.HERE = HERE  # Apply the pinned installer checks to this study's patch.
    players = press.installed(root, vars(previous))
    pin = players["candidate"]
    sample = read(root / "sample.json")["runs"]["challenger"]
    assert sample["input_timeouts"] == 0 and sum(row["receipts"] for row in sample["relay_ms"].values()) == 592
    prior = read(root / "prior.json")
    assert prior["variants"] == 48 and prior["rejected"] == 96 and prior["incomplete"] == 4
    for name in ("rwheel", "notturn"):
        assert prior["openings"][name]["response"]["policy"] == "retry"
    current = read(root / "scope.json")
    assert current["incomplete"] == 2 and current["twhols"]["opening"]["policy"] == "retry"
    assert len(current["checks"]) == 8
    for row in current["checks"]:
        assert (row["positive"], row["negative"], row["objectives"]) == (10, 12, 12)
    panels = [
        (read(root / "earlier.json"), "round-clauses"),
        (prior["panel"], "repeated-controls"),
        (current["panel"], "short-press"),
    ]
    counts = {}
    for report, folder in panels:
        reference = read(rounds / folder / "freeze.json")
        score = previous.count(report, pin, reference["deck"], reference["heads"])
        assert score["mixed"] == 18 and score["practice"] == 12 and score["negatives"] == 18
        assert not score["false_launch"] and not score["false_retry"]
        counts[folder] = score

    scripts = {name: digest(HERE / name) for name in ("study.py", "compare.py", "decision.py", "scope.py")}
    for path in ("short-press/prior.py", "repeated-controls/held.py", "repeated-controls/references.py"):
        scripts[path] = digest(rounds / path)
    reports = ("checks/qualification.json", "build.json", "sample.json", "estimate.json", "retained.json",
               "prior.json", "scope.json", "references.json", "earlier.json")
    return dict(players=players, games=previous.GAMES, heads=HEADS, deck=DECK, previous=counts,
                scripts=scripts, patch=digest(HERE / "round-clauses.patch"),
                reports={name: digest(root / name) for name in reports}, familiar=FAMILIAR,
                assignment="two parent skips then two matches in author order, headings before deck, then unused",
                thresholds=dict(positives=25, gain=1, negatives=18, false_retry=0, independent_wins=1,
                                twhols_recovery=True, losses=0, input_errors=0, direct_matches=299))


def live_pair(root, name, case, game, summary):
    assert case["order"] == game["order"] and case["seed"] == game["seed"]
    points = {}
    for role, pin in summary["players"].items():
        path = root / "episodes" / name / f"{role}.json"
        arm = game["live"][role]
        report = read(path, arm["report"])
        assert report["registration"] == summary["registration"] and report["notebook"] == pin
        assert report["archive"] == arm["archive"] and digest(path.with_suffix(".tar.xz")) == arm["archive"]["sha256"]
        record = report["recorded"]
        assert record["seed"] == case["seed"] and record["calls"] == arm["calls"]
        assert (record["first_action"], record["steps"], record["receipts"]) == (arm["first_action"], 299, 298)
        assert record["pictures"] == 1196 and report["replay"]["matching"] == 299
        points[role] = record["scores"]["60"]["points"]
        assert points[role] == arm["points"]["60"]
    delta = points["candidate"] - points["parent"]
    assert delta == game["candidate_minus_parent"]["60"]
    return delta


def decide(root, lock, previous):
    assert read(root / "freeze.json") == lock
    rule = lock["thresholds"]
    held, language, positives = {}, {}, {}
    for role, pin in lock["players"].items():
        path = root / f"held-{role}.json"
        held[role] = digest(path)
        counts = previous.count(read(path), pin, DECK, HEADS)
        language[role] = counts
        positives[role] = counts["mixed"] + counts["practice"]

    report = read(root / "summary.json")
    plan = read(root / "registration.json", report["registration"])
    assert report["players"] == lock["players"] == plan["players"]
    assert plan["freeze"] == report["freeze"] == digest(root / "freeze.json")
    assert plan["heads"] == report["heads"] == HEADS and plan["deck"] == DECK
    assert plan["held_parent"] == held["parent"] and plan["study"] == lock["scripts"]["study.py"]
    assert plan["names"] == lock["games"] == list(report["games"])
    totals = report["totals"]
    assert totals["steps"] == totals["replayed"] == 3588 and totals["minutes"] == 12
    assert totals["pictures"] == 14352 and totals["receipts"] == 3576

    deltas = {}
    for name, game in report["games"].items():
        case = plan["games"][name]
        if name in FAMILIAR:
            assert case["instruction"] == {"suite": "short-press", "id": FAMILIAR[name]}
        else:
            assert case["instruction"]["suite"] in ("practice", "mixed")
        deltas[name] = live_pair(root, name, case, game, report)
    wins = [name for name, delta in deltas.items() if delta > 0]
    losses = [name for name, delta in deltas.items() if delta < 0]
    independent = [name for name in wins if name not in FAMILIAR]
    outcomes = dict(wins=len(wins), ties=len(deltas) - len(wins) - len(losses), losses=len(losses))
    assert outcomes == report["outcomes"]
    idle = report["games"]["twhols"]["live"]
    recovered = ("twhols" in wins and idle["parent"]["calls"] == {"skip": 299}
                 and idle["candidate"]["first_action"] == 4)

    direct = read(root / "compare.json")
    assert direct["registration"] == report["registration"] and direct["players"] == lock["players"]
    assert direct["summary"] == digest(root / "summary.json") and direct["game"] == "notturn"
    assert direct["opening"]["policy"] == "retry" and direct["passed"]
    assert direct["controls"] == plan["games"]["notturn"]["registry"]["controls"]
    assert direct["usual_controls"] == plan["games"]["notturn"]["usual_controls"]
    after = language["candidate"]
    gain = positives["candidate"] - positives["parent"]
    passed = dict(positives=positives["candidate"] >= rule["positives"], gain=gain >= rule["gain"],
                  negatives=after["negatives"] == rule["negatives"] and not after["false_launch"],
                  first_only=after["false_retry"] == rule["false_retry"],
                  recovered=recovered == rule["twhols_recovery"],
                  direct=direct["replayed"] == direct["matched"] == rule["direct_matches"],
                  independent=len(independent) >= rule["independent_wins"], losses=len(losses) <= rule["losses"],
                  inputs=totals["attempts_with_input_errors"] == rule["input_errors"])
    selected = lock["players"]["candidate" if all(passed.values()) else "parent"]
    return dict(freeze=report["freeze"], players=lock["players"], held=held, language=language, positives=positives,
                gain=gain, summary=direct["summary"], comparison=digest(root / "compare.json"),
                outcomes=outcomes, independent_wins=independent, losses=losses, passed=passed, selected=selected)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "decide", "check"))
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("root", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    rounds = args.benchmarks.resolve() / "round-entry"
    study = rounds / "short-press/study.py"
    assert digest(study) == REPLAY
    load = run_path(str(study))["load"]
    press = load(rounds / "short-press/decision.py", CHECKS)
    previous = load(rounds / "repeated-controls/decision.py", press.REFERENCE)
    lock = freeze(args.root, rounds, press, previous)
    data = lock if args.mode == "freeze" else decide(args.root, lock, previous)
    path = args.root / ("freeze.json" if args.mode == "freeze" else "outcome.json")
    if args.mode == "check":
        assert read(path) == data
    else:
        with path.open("x") as stream:
            print(json.dumps(data, indent=2, allow_nan=False), file=stream)
    print(path.name, digest(path))
