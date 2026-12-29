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
    old = benchmarks / "unseen-roads/repair"
    assert digest(old / "build.json") == setup["builder"]["PARENT"]
    baseline = read(old / "build.json")
    build = read(root / "build.json")
    assert build["parent"] == baseline["notebook"]
    assert build["files"].keys() == baseline["files"].keys()
    assert [k for k, v in build["files"].items() if baseline["files"][k] != v] == ["moving_lanes.py"]
    followup = "grammar.patch" in build["patches"]
    required = {"directions.patch", "marker.patch"}
    if followup:
        required.add("grammar.patch")
    assert set(build["patches"]) == required
    for path, pin in build["patches"].items():
        assert digest(HERE / path) == pin
    judge = benchmarks / "road-crossing/summary.py"
    assert digest(judge) == "169e038b2a82879068c19474659d10db36030ceb3e81c23653016d596915e5b2"
    review = run_path(str(judge))
    checks = review["retention"](root, build)
    suites = dict(routes=10, roles=10, strips=7, directions=10, marker=6)
    if followup:
        suites["grammar"] = 9
    for name, count in suites.items():
        data = read(root / (name + "-tests.json"))
        assert data["modules"] == read(root / "traffic-tests.json")["modules"]
        checks[name] = data["passed"] and data["tests"] == count

    earlier, revised = read(HERE / "before.json"), read(root / "after.json")
    assert [earlier["notebook"], revised["notebook"]] == [baseline["notebook"], build["notebook"]]
    for item in (earlier, revised):
        assert item["development"]["source"] == digest(HERE / "phrasing.json")
    checks["instructions"] = revised["forward"] == 13 and revised["development"]["withheld"] == 12
    if followup:
        first = read(HERE / "build.json")
        camera_test = read(root / "before.json")
        assert camera_test["notebook"] == first["notebook"]
        assert len(revised["fourth"]) == 4
        assert set(camera_test["fourth"]) == set(revised["fourth"])
        checks["fourth"] = all(row["binding"] and row["binding"][0] == row["forward"]
                               for row in revised["fourth"].values())
    prior = HERE / "fresh" if followup else old / "fresh"
    expected = setup["FOURTH_TEST" if followup else "LAST_TEST"]
    assert digest(prior / "registration.json") == expected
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
        controls = read(folder / "controls.json")
        report = read(folder / "results.json")
        for index, (name, case) in enumerate(plan["cases"].items()):
            control = controls["observations"][name]
            assert control["active"] == control["score"] == 1 and control["first_action"] == 4
            assert case["order"] == (["trial", "parent"] if index % 2 else ["parent", "trial"])
            game = report["games"][name]
            if group == "retry":
                assert plan["controls"] == archive["controls"] and case == archive["cases"][name]
                assert game["players"]["parent"] == read(prior / "results.json")["games"][name]["players"]["parent"]
            if group == "fresh":
                authors = read(root / "authors.json")
                for key, ext in (("manifest", ".json"), ("html", ".html")):
                    file = HERE / ("next-games" if followup else "games") / (name + ext)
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
