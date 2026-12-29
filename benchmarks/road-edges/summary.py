"""Check the paired camera runs, retained behavior and predeclared crossing target."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json
import sys


HERE = Path(__file__).resolve().parent
setup = run_path(str(HERE / "prepare.py"))
read, digest = setup["read"], setup["digest"]


def check(root, benchmarks, known, retry, fresh):
    old = benchmarks / "curb-detection/followup"
    assert digest(old / "build.json") == setup["builder"]["PARENT"]
    baseline = read(old / "build.json")
    build = read(root / "build.json")
    assert build["parent"] == baseline["notebook"]
    assert build["files"].keys() == baseline["files"].keys()
    assert [k for k, v in build["files"].items() if baseline["files"][k] != v] == ["moving_lanes.py"]
    assert set(build["patches"]) == {"route.patch", "edge.patch"}
    for path, pin in build["patches"].items():
        assert digest(HERE / path) == pin
    judge = benchmarks / "road-crossing/summary.py"
    assert digest(judge) == "169e038b2a82879068c19474659d10db36030ceb3e81c23653016d596915e5b2"
    review = run_path(str(judge))
    checks = review["retention"](root, build)
    suites = dict(routes=10, roles=10, strips=7, directions=10, marker=6, grammar=9, edge=6, route=7)
    for name, count in suites.items():
        data = read(root / (name + "-tests.json"))
        assert data["modules"] == read(root / "traffic-tests.json")["modules"]
        checks[name] = data["passed"] and data["tests"] == count

    report = read(root / "comparison.json")
    cases = report["games"]
    assert len(cases) == 21
    example_pin = digest(old.parent / "phrasing.json")
    for role, book in (("old", baseline), ("new", build)):
        reader = report[role]
        assert reader["notebook"] == book["notebook"]
        assert reader["reader"] == book["files"]["moving_lanes.py"]
        assert reader["development"]["source"] == example_pin
        assert reader["forward"] == sum(bool(case[role]["binding"])
                                         and case[role]["binding"][0] == case["forward"]
                                         for case in cases.values())
    for case in cases.values():
        assert sum(case["counts"].values()) == 149
    for key, value in report["totals"].items():
        assert value == sum(case["counts"][key] for case in cases.values())
    examples = report["new"]["development"]
    checks["instructions"] = report["new"]["forward"] == 21 and examples["correct"] == examples["withheld"] == 12
    checks["calibration"] = (cases["Fennec Run"]["new"]["identified"] == 149
                             and cases["Rush Hour Crab"]["new"]["identified"] == 149
                             and report["totals"]["lost"] == report["totals"]["moved"] == 0)
    prior = old / "fresh"
    assert digest(prior / "registration.json") == setup["PRIOR"]
    archive = read(prior / "registration.json")
    groups = {}
    recorded = dict(steps=0, pictures=0, receipts=0)
    slowest = 0
    for group, pin in (("known", known), ("retry", retry), ("fresh", fresh)):
        folder = root / group
        plan = read(folder / "registration.json")
        mode = setup["MODES"][group]
        names = review["setup"]["GROUPS"][mode]
        assert plan["series"]["set"] == mode and tuple(plan["cases"]) == names
        review["setup"]["GROUPS"][group] = names
        scores = review["comparison"](root, group, pin, build)
        assert plan["fps"] == 20 and plan["grid"] == 4 and plan["max_relay_ms"] == 200
        assert plan["control_seconds"] == 6
        controls = read(folder / "controls.json")
        report = read(folder / "results.json")
        for index, (name, case) in enumerate(plan["cases"].items()):
            control = controls["observations"][name]
            assert control["active"] == control["score"] == 1 and control["first_action"] == 4
            assert control["receipts"] == 28 and control["pictures"] == 116
            assert case["seconds"] == 30 and control["relay_ms"]["maximum"] < 200
            assert case["order"] == (["trial", "parent"] if index % 2 else ["parent", "trial"])
            game = report["games"][name]
            if group == "retry":
                assert plan["controls"] == archive["controls"] and case == archive["cases"][name]
                assert game["players"]["parent"] == read(prior / "results.json")["games"][name]["players"]["parent"]
            if group == "fresh":
                authors = read(root / "authors.json")
                for key, ext in (("manifest", ".json"), ("html", ".html")):
                    file = HERE / "games" / (name + ext)
                    assert digest(file) == authors[file.name] == case[key]
            for role in (["trial"] if group == "retry" else plan["books"]):
                record = game["players"][role]
                for key in recorded:
                    recorded[key] += record[key]
                slowest = max(slowest, record["relay_ms"]["maximum"])
        wins = sum(item["trial"]["score"] > item["parent"]["score"] for item in scores.values())
        losses = sum(item["trial"]["score"] < item["parent"]["score"] for item in scores.values())
        assert (wins, losses) == (report["outcomes"]["trial"], report["outcomes"]["parent"])
        rows = {role: sum(g[role]["score"] for g in scores.values()) for role in plan["books"]}
        groups[group] = dict(games=scores, wins=wins, losses=losses, rows=rows)
    assert recorded == dict(steps=2086, pictures=8344, receipts=2072)
    checks.update(known=groups["known"]["rows"]["trial"] >= 6,
                  transfer=groups["fresh"]["wins"] >= 2,
                  no_losses=groups["known"]["losses"] == groups["fresh"]["losses"] == 0)
    return dict(groups=groups, checks=checks, recorded=recorded, longest_ms=slowest, passed=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("benchmarks", type=Path)
    for group in setup["MODES"]:
        cli.add_argument(group)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(**vars(args)), indent=2, allow_nan=False))
