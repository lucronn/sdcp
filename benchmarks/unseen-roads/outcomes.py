"""Check the two sets of familiar roads and the new, separately registered test."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys


config = run_path(str(Path(__file__).with_name("again.py")))
digest, read = config["digest"], config["read"]


def check(root, benchmarks, known, prior, repeat, fresh):
    earlier = benchmarks / "road-crossing"
    assert digest(earlier / "summary.py") == "169e038b2a82879068c19474659d10db36030ceb3e81c23653016d596915e5b2"
    assert digest(earlier / "prepare.py") == config["first"]["PREPARE"]
    review = run_path(str(earlier / "summary.py"))
    build = read(root / "build.json")
    assert build["parent"] == config["first"]["TRIAL"] and build["notebook"] == config["PLAYER"]
    for patch, pin in build["patches"].items():
        assert digest(root.parent / patch) == pin
    gates = review["retention"](root, build)
    for test, count in (("routes", 10), ("roles", 10), ("strips", 7)):
        result = read(root / (test + "-tests.json"))
        assert result["modules"] == read(root / "traffic-tests.json")["modules"]
        gates[test] = result["passed"] and result["tests"] == count
    groups = {}
    step_counts = {"steps": 0, "receipts": 0, "pictures": 0}
    previous = {"prior": earlier / "transfer", "repeat": root.parent / "transfer",
                "known": root.parent / "rematch"}
    old_games = set()
    for group, pin in (("known", known), ("prior", prior), ("repeat", repeat), ("fresh", fresh)):
        folder = root / group
        registration = read(folder / "registration.json")
        mode = "rematch" if group == "known" else "transfer"
        assert registration["series"]["set"] == mode
        names = review["setup"]["GROUPS"][mode]
        assert tuple(registration["cases"]) == names
        # The established comparison reads each group from a directory of the same name.
        review["setup"]["GROUPS"][group] = names
        scores = review["comparison"](root, group, pin, build)
        report = read(folder / "results.json")
        if group in previous:
            original = previous[group]
            assert digest(original / "registration.json") == config["REPEATS"][group]
            old = read(original / "registration.json")
            assert old["cases"] == registration["cases"] and old["controls"] == registration["controls"]
            for name, case in old["cases"].items():
                old_games.add(case["html"])
                assert (read(original / "results.json")["games"][name]["players"]["parent"]
                        == report["games"][name]["players"]["parent"])
            roles = ["trial"]
        else:
            authors = read(root / "authors.json")
            assert len(authors) == 2 * len(names)
            for index, (name, case) in enumerate(registration["cases"].items()):
                assert case["html"] not in old_games
                old_games.add(case["html"])
                assert case["order"] == (["trial", "parent"] if index % 2 else ["parent", "trial"])
                for field, ext in (("html", ".html"), ("manifest", ".json")):
                    path = root.parent / "fresh-games" / (name + ext)
                    assert digest(path) == authors[path.name] == case[field]
            roles = ["parent", "trial"]
        for control in read(folder / "controls.json")["observations"].values():
            assert control["active"] == control["score"] == 1 and control["first_action"] == 4
        for game in report["games"].values():
            for role in roles:
                for key in step_counts:
                    step_counts[key] += game["players"][role][key]
        groups[group] = dict(games=scores, wins=report["outcomes"]["trial"], losses=report["outcomes"]["parent"],
                             rows={k: sum(pair[k]["score"] for pair in scores.values()) for k in registration["books"]})
    gates.update(known=groups["known"]["rows"]["trial"] >= 6, transfer=groups["fresh"]["wins"] >= 2,
                 no_losses=groups["known"]["losses"] == groups["fresh"]["losses"] == 0)
    assert step_counts == dict(steps=2533, pictures=10132, receipts=2516)
    return dict(groups=groups, recorded=step_counts, gates=gates, passed=all(gates.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("benchmarks", type=Path)
    for name in ("known", "prior", "repeat", "fresh"):
        cli.add_argument(name)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(**vars(args)), indent=2, allow_nan=False))
