"""Validate the frozen player pair and count independent control lines and live wins."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
PARENT = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
GAMES = ["divarr", "twhols", "parking", "rolls", "rwheel", "notturn"]
DECK = "1b5bcc372be489f021b2370b4a77551d1578ab4695ac43b0fa17215615adea49"
HEADS = "6b1e07556505a5a44583ac9c515b8191ed82c370f2b6771d56f7d9bbe4bf6ca0"
QUALIFIER = "c9fefe14a488475cdf89961d95fee8e1fef7fa9138f4187ee37bde02beffc3d7"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def count(audit, pin, deck, heads):
    assert (audit["notebook"], audit["deck"], audit["heads"]) == (pin, deck, heads)
    rows = audit["results"]
    assert len(rows) == len({(r["suite"], r["id"]) for r in rows}) == 48
    assert Counter(r["expected"] for r in rows) == {"retry": 24, "first": 6, "skip": 18}
    scores = dict(mixed=0, practice=0, negatives=0, false_launch=0, false_retry=0)
    for row in rows:
        expected = row["expected"]
        decisions = row["decisions"]
        assert set(decisions) == {"labelled", "written"}
        assert all(len(group) == 3 for group in decisions.values())
        replies = [reply for group in decisions.values() for reply in group]
        matched = all(reply == expected for reply in replies)
        assert matched == row["matched"]
        if expected == "skip":
            scores["negatives"] += matched
            scores["false_launch"] += not matched
        else:
            scores[row["suite"]] += matched
            if expected == "first":
                scores["false_retry"] += any(
                    (reply.get("policy") if isinstance(reply, dict) else reply) == "retry" for reply in replies
                )
    assert scores == audit["counts"]
    return scores


def lock(root):
    # Only hashes of the independently authored files are read at registration.
    assert digest(root / "deck.json") == DECK and digest(root / "heads.json") == HEADS
    checks = root / "checks"
    report = read(checks / "qualification.json")
    manifest = read(root / "build.json")
    pin = manifest["notebook"]
    assert report["notebook"] == report["normal_rebuild"] == pin != PARENT
    assert report["parent"] == manifest["previous"] == PARENT
    assert report["agent"] == manifest["files"]["agent.py"] and report["changed"] == ["agent.py"]
    assert report["qualifier"] == QUALIFIER and report["patch_builds"] == 2
    assert report["patch"] == manifest["patches"]["round-clauses.patch"] == digest(HERE / "round-clauses.patch")
    assert report["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert report["road_matches_previous"] and sum(report["retained_road_tests"].values()) == 77
    assert digest(checks / "commands.jsonl") == report["commands"]
    logs = [json.loads(row) for row in (checks / "commands.jsonl").read_bytes().splitlines()]
    assert len(logs) == 27 and all(row["exit"] == 0 for row in logs)
    for path, expected in report["reports"].items():
        assert digest(checks / path) == expected, path
    language = report["language"]["candidate"]
    assert language["matrix"] == 144
    assert language["both_forms"]["retry"] >= 50 and language["both_forms"]["first"] >= 14
    history = read(root / "retained.json")
    assert history["candidate"] == pin and history["control"] == PARENT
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
    earlier = count(read(root / "earlier.json"), pin,
                    "5cfa07e1cc635fe8a6c724a9e68487c1d3a1bf16a484d5d84633b4e3b4c19ae7",
                    "90c3acbb8762de3de62b5c1a7532ad53e3a16155eddbb19ee79292f11e3a8c0b")
    assert not earlier["false_launch"] and not earlier["false_retry"]
    assert earlier["mixed"] + earlier["practice"] >= 27
    players = dict(parent=PARENT, candidate=pin)
    for role, book in players.items():
        replay = read(root / f"replay-{role}.json")
        assert replay["notebook"] == book and list(replay["games"]) == GAMES
        for game in replay["games"].values():
            assert game["steps"] == 299 and game["following_receipts"] == 298
            assert game["replies"]["direct"]["matched"] == 299
            drawn = game["replies"]["drawn"]
            if role == "candidate":
                assert drawn["matched"] == 299
            assert drawn["supported_archived_scores"] == (game["scores"] if drawn["matched"] == 299 else None)
    files = ["checks/qualification.json", "build.json", "retained.json", "references.json", "sample.json",
             "earlier.json", "replay-parent.json", "replay-candidate.json"]
    scripts = ["decision.py", "study.py", "held.py", "prior.py", "references.py"]
    return dict(players=players, games=GAMES, patch=report["patch"], deck=DECK, heads=HEADS, earlier=earlier,
                scripts={path: digest(HERE / path) for path in scripts},
                reports={path: digest(root / path) for path in files},
                thresholds=dict(earlier=27, positives=25, gain=1, negatives=18, false_retry=0,
                                wins=2, losses=0, input_errors=0))


def decide(root, frozen):
    assert read(root / "freeze.json") == frozen
    rule = frozen["thresholds"]
    language, reports = {}, {}
    for role, pin in frozen["players"].items():
        path = root / f"held-{role}.json"
        language[role] = count(read(path), pin, DECK, HEADS)
        reports[role] = digest(path)
    summary = read(root / "summary.json")
    assert summary["freeze"] == digest(root / "freeze.json") and summary["players"] == frozen["players"]
    assert summary["heads"] == HEADS and list(summary["games"]) == GAMES
    assert summary["registration"] == digest(root / "registration.json")
    totals = summary["totals"]
    assert totals["steps"] == totals["replayed"] == 3588
    assert totals["receipts"] == 3576 and totals["pictures"] == 14352
    outcomes = dict(wins=0, losses=0, ties=0)
    for name, game in summary["games"].items():
        for role, arm in game["live"].items():
            path = root / "episodes" / name / f"{role}.json"
            assert digest(path) == arm["report"]
            assert digest(path.with_suffix(".tar.xz")) == arm["archive"]["sha256"]
            assert read(path)["recorded"]["scores"]["60"]["points"] == arm["points"]["60"]
        delta = game["live"]["candidate"]["points"]["60"] - game["live"]["parent"]["points"]["60"]
        assert delta == game["candidate_minus_parent"]["60"]
        outcomes["wins" if delta > 0 else "losses" if delta < 0 else "ties"] += 1
    assert outcomes == summary["outcomes"]
    positives = {role: result["practice"] + result["mixed"] for role, result in language.items()}
    gain = positives["candidate"] - positives["parent"]
    after = language["candidate"]
    passed = dict(positives=positives["candidate"] >= rule["positives"], gain=gain >= rule["gain"],
                  negatives=after["negatives"] == rule["negatives"] and not after["false_launch"],
                  first_only=after["false_retry"] == rule["false_retry"],
                  wins=outcomes["wins"] >= rule["wins"], losses=outcomes["losses"] <= rule["losses"],
                  inputs=totals["attempts_with_input_errors"] == rule["input_errors"])
    choice = "candidate" if all(passed.values()) else "parent"
    return dict(freeze=summary["freeze"], players=frozen["players"], held=reports, language=language,
                positives=positives, gain=gain, summary=digest(root / "summary.json"), outcomes=outcomes,
                passed=passed, selected=frozen["players"][choice])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "decide", "check"))
    cli.add_argument("root", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    frozen = lock(args.root)
    data = frozen if args.mode == "freeze" else decide(args.root, frozen)
    path = args.root / ("freeze.json" if args.mode == "freeze" else "outcome.json")
    if args.mode == "check":
        assert data == read(path)
    else:
        with path.open("x") as stream:
            print(json.dumps(data, indent=2, allow_nan=False), file=stream)
    print(path.name, digest(path))
