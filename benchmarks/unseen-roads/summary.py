"""Validate the frozen notebook against the five game pairs and retained evidence."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json
import sys


config = run_path(str(Path(__file__).with_name("prepare.py")))
read, digest = config["read"], config["digest"]


def check(root, benchmarks, rematch, transfer):
    previous = benchmarks / "road-crossing"
    assert digest(previous / "summary.py") == "169e038b2a82879068c19474659d10db36030ceb3e81c23653016d596915e5b2"
    assert digest(previous / "prepare.py") == config["PREPARE"]
    assert digest(root / "build.json") == digest(previous / "followup/build.json") == config["BUILD"]
    helpers = run_path(str(previous / "summary.py"))
    build = read(root / "build.json")
    assert build["notebook"] == config["TRIAL"]
    checks = helpers["retention"](previous / "followup", build)
    routes = read(previous / "followup/routes-tests.json")
    assert routes["modules"] == read(previous / "followup/traffic-tests.json")["modules"]
    checks["route_tests"] = routes["passed"] and routes["tests"] == 10
    known = helpers["comparison"](root, "rematch", rematch, build)
    games = helpers["comparison"](root, "transfer", transfer, build)
    cross = read(root / "rematch/registration.json")["cases"]
    assert cross == read(previous / "rematch/registration.json")["cases"]
    plan = read(root / "transfer/registration.json")
    authors = read(root / "authors.json")
    assert len(authors) == 2 * len(games)
    seen = {case["html"] for case in read(previous / "transfer/registration.json")["cases"].values()}
    for index, (game, case) in enumerate(plan["cases"].items()):
        assert case["html"] not in seen
        seen.add(case["html"])
        assert case["order"] == (["trial", "parent"] if index % 2 else ["parent", "trial"])
        for field, ext in (("html", ".html"), ("manifest", ".json")):
            path = root / "games" / (game + ext)
            assert digest(path) == authors[path.name] == case[field]
    for group in ("rematch", "transfer"):
        for control in read(root / group / "controls.json")["observations"].values():
            assert control["active"] == control["score"] == 1 and control["first_action"] == 4
    pairs = known | games
    wins = sum(pair["trial"]["score"] > pair["parent"]["score"] for pair in games.values())
    losses = sum(pair["trial"]["score"] < pair["parent"]["score"] for pair in pairs.values())
    totals = {role: sum(pair[role]["score"] for pair in games.values()) for role in plan["books"]}
    max_ms = max(card["max_ms"] for pair in pairs.values() for card in pair.values())
    checks.update(known=known["cross"]["trial"]["score"] >= 6, transfer=wins >= 2, no_losses=losses == 0)
    return dict(known=known, unseen=games, unseen_rows=totals, unseen_wins=wins, losses=losses,
                max_ms=max_ms, checks=checks, passed=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("rematch")
    cli.add_argument("transfer")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(**vars(args)), indent=2, allow_nan=False))
