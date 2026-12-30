"""Register the two players and score the short-press comparison."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
DECK = "e1d00d52ff9a8177e708509e51f1efcbcf0e491da1441f7d1ab4df1a9956e699"
HEADS = "ce6f20a4de9b6b2f2f9151e0d24e000dd6e6ae22fa787fd441642094b4ea671a"
REFERENCE = "28008fe7353cff6871cb721a14988513f14962bf154ca1c4a4059fac7e0997ac"
TARGETS = ("rwheel", "notturn")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def installed(root, previous):
    checks = root / "checks"
    report = read(checks / "qualification.json")
    manifest = read(root / "build.json")
    pin = manifest["notebook"]
    parent = previous["PARENT"]
    assert report["notebook"] == report["normal_rebuild"] == pin != parent
    assert report["parent"] == manifest["previous"] == parent
    assert report["agent"] == manifest["files"]["agent.py"] and report["changed"] == ["agent.py"]
    assert report["qualifier"] == previous["QUALIFIER"] and report["patch_builds"] == 2
    assert report["patch"] == manifest["patches"]["round-clauses.patch"] == digest(HERE / "round-clauses.patch")
    assert report["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert report["road_matches_previous"] and sum(report["retained_road_tests"].values()) == 77
    assert digest(checks / "commands.jsonl") == report["commands"]
    logs = [json.loads(row) for row in (checks / "commands.jsonl").read_bytes().splitlines()]
    assert len(logs) == 27 and all(row["exit"] == 0 for row in logs)
    for name, expected in report["reports"].items():
        assert digest(checks / name) == expected, name
    language = report["language"]["candidate"]
    assert language["matrix"] == 144
    assert language["both_forms"]["retry"] >= 55 and language["both_forms"]["first"] == 16
    history = read(root / "retained.json")
    assert history["candidate"] == pin and history["control"] == parent
    assert history["matches_fresh"] == 9568 and history["resets"] == 31
    assert history["unchanged"] == 32 and not history["changed"]
    refs = read(root / "references.json")
    assert refs["notebook"] == pin and len(refs["actions"]) == 4 and len(refs["rejected"]) == 13
    assert all(action == ["skip", {}] for action in refs["rejected"].values())
    stock = read(root / "sample.json")
    assert stock["passed"] and stock["runs"]["challenger"]["notebook"] == pin
    assert len(stock["comparison"]) == 4
    assert all(r["qualifies"] and r["matching_controls"] == r["matching_pictures"] == 149
               for r in stock["comparison"].values())
    return {"parent": parent, "candidate": pin}


def lock(root, directory, previous):
    # Read the independent panels as opaque bytes until the freeze is posted.
    assert digest(root / "deck.json") == DECK and digest(root / "heads.json") == HEADS
    players = installed(root, previous)
    pin = players["candidate"]
    prior = read(root / "prior.json")
    assert prior["variants"] == 48 and prior["rejected"] == 96 and prior["incomplete"] == 4
    for game in TARGETS:
        reply = prior["openings"][game]["response"]
        assert reply["policy"] == "retry" and reply["action"] == ["press_key", {"key": "Space", "hold_ms": 100}]
    earlier = read(root / "earlier.json")
    counts = []
    for panel, name in ((earlier, "earlier.json"), (prior["panel"], "held-candidate.json")):
        original = read(directory / name)
        score = previous["count"](panel, pin, original["deck"], original["heads"])
        assert score["negatives"] == 18 and not score["false_launch"] and not score["false_retry"]
        for before, after in zip(original["results"], panel["results"], strict=True):
            if before["matched"]:
                assert before == after
        counts.append(score["practice"] + score["mixed"])
    assert sum(counts) >= 58
    scripts = {name: digest(HERE / name) for name in ("decision.py", "study.py", "prior.py")}
    scripts.update({name: digest(directory / name) for name in ("references.py", "held.py")})
    files = ["checks/qualification.json", "build.json", "references.json", "retained.json",
             "earlier.json", "prior.json", "sample.json"]
    return dict(players=players, games=previous["GAMES"], prior=counts, scripts=scripts,
                heads=HEADS, deck=DECK, patch=digest(HERE / "round-clauses.patch"),
                reports={name: digest(root / name) for name in files},
                assignment="first two parent skips then two matches, headings before deck, then prior lines 5 and 6",
                thresholds=dict(previous=58, positives=25, gain=1, negatives=18, false_retry=0,
                                recovered=2, independent_wins=1, losses=0, input_errors=0))


def decide(root, frozen, previous):
    assert read(root / "freeze.json") == frozen
    rule = frozen["thresholds"]
    language, reports = {}, {}
    for role, pin in frozen["players"].items():
        path = root / f"held-{role}.json"
        language[role] = previous["count"](read(path), pin, DECK, HEADS)
        reports[role] = digest(path)
    summary = read(root / "summary.json")
    assert summary["freeze"] == digest(root / "freeze.json") and summary["players"] == frozen["players"]
    assert summary["heads"] == HEADS and list(summary["games"]) == frozen["games"]
    assert summary["registration"] == digest(root / "registration.json")
    plan = read(root / "registration.json")
    assert plan["held_parent"] == reports["parent"] and plan["study"] == frozen["scripts"]["study.py"]
    assert plan["deck"] == DECK and plan["heads"] == HEADS and plan["freeze"] == summary["freeze"]
    totals = summary["totals"]
    assert totals["steps"] == totals["replayed"] == 3588
    assert totals["receipts"] == 3576 and totals["pictures"] == 14352
    wins, losses, recoveries = [], [], []
    for name, game in summary["games"].items():
        case = plan["games"][name]
        assert (case["instruction"]["suite"] == "repeated-controls") == (name in TARGETS)
        assert case["order"] == game["order"] and case["seed"] == game["seed"]
        for role, arm in game["live"].items():
            path = root / "episodes" / name / f"{role}.json"
            assert digest(path) == arm["report"]
            assert digest(path.with_suffix(".tar.xz")) == arm["archive"]["sha256"]
            card = read(path)
            assert card["registration"] == summary["registration"] and card["notebook"] == frozen["players"][role]
            assert card["recorded"]["scores"]["60"]["points"] == arm["points"]["60"]
            assert card["replay"]["matching"] == 299 and card["recorded"]["receipts"] == 298
        parent, trial = game["live"]["parent"], game["live"]["candidate"]
        delta = trial["points"]["60"] - parent["points"]["60"]
        assert delta == game["candidate_minus_parent"]["60"]
        if delta > 0:
            wins.append(name)
            if name in TARGETS and parent["calls"] == {"skip": 299} and trial["first_action"] == 4:
                recoveries.append(name)
        elif delta < 0:
            losses.append(name)
    outcomes = dict(wins=len(wins), losses=len(losses), ties=6 - len(wins) - len(losses))
    assert outcomes == summary["outcomes"]
    independent = [name for name in wins if name not in TARGETS]
    positives = {role: scores["practice"] + scores["mixed"] for role, scores in language.items()}
    gain = positives["candidate"] - positives["parent"]
    after = language["candidate"]
    passed = dict(positives=positives["candidate"] >= rule["positives"], gain=gain >= rule["gain"],
                  negatives=after["negatives"] == rule["negatives"] and not after["false_launch"],
                  first_only=after["false_retry"] == rule["false_retry"],
                  recovered=len(recoveries) == rule["recovered"],
                  independent=len(independent) >= rule["independent_wins"], losses=len(losses) <= rule["losses"],
                  inputs=totals["attempts_with_input_errors"] == rule["input_errors"])
    choice = "candidate" if all(passed.values()) else "parent"
    return dict(freeze=summary["freeze"], players=frozen["players"], held=reports, language=language,
                positives=positives, gain=gain, summary=digest(root / "summary.json"), outcomes=outcomes,
                recovered=recoveries, independent_wins=independent, losses=losses,
                passed=passed, selected=frozen["players"][choice])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "decide", "check"))
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("root", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    directory = args.benchmarks.resolve() / "round-entry/repeated-controls"
    assert digest(directory / "decision.py") == REFERENCE
    previous = run_path(str(directory / "decision.py"))
    frozen = lock(args.root, directory, previous)
    data = frozen if args.mode == "freeze" else decide(args.root, frozen, previous)
    path = args.root / ("freeze.json" if args.mode == "freeze" else "outcome.json")
    if args.mode == "check":
        assert data == read(path)
    else:
        with path.open("x") as stream:
            print(json.dumps(data, indent=2, allow_nan=False), file=stream)
    print(path.name, digest(path))
