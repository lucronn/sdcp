"""Compare the pointer openings, prior complete traces and exact first replies."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


PARENT = "20ad02903e449c418e57c02b1fb8cd13f876a3cfe1499a44bbcd66a4f07d4f72"
GRADER = "fa72bb465ee59e9a275ad8de341d358012a551632d7120b2ddb4d892e1fa22da"
# Published #385 reports. Compare the actual successful cases, not just their totals.
ARCHIVE = {
    "audit": "961b3c625226ecf40ed3723e45191536da9af75d0c3c022bfe439fe32ec336a7",
    "new": "d9993eef33059483585bf78a3260c6c0db1292d3fd9d952b03295a6c51e1c791",
    "blind": "843cc7d2e22eff559f2ad509e98bfc983fc7873f14b087bc7c20061bc07b22eb",
    "controls": "fadf8ea3660f2e4f349c8ca89b510c19e0e0986d0a44a13f12b4d963d90063f3",
    "objectives": "3868cb23691c5996b4b48c34690057d07e2c9b9e8a8e11a582795f1b8e93214f",
    "conflicts": "c1eb0d674db1de2d534486705cf9af4f0a79329bd1ca92f46affe50030f4e41c",
}
GAMES = ("drag", "aim")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def archived_openings(reports, archive, grader, tools):
    reference = archive["audit"]
    layouts = grader["LAYOUTS"]
    groups = {name: [] for name in (*layouts, "new", "blind", *grader["REWRITES"])}
    for suffix in ("audit", "new", "blind"):
        saved = archive[suffix]
        before, after = reports[suffix]
        for report in (before, after):
            grader["check_audit"](report, tools, saved["fresh"], reference)
        for game, case in saved["cases"].items():
            old, new = (r["cases"][game]["results"] for r in (before, after))
            for group, variants in layouts.items():
                for variant in variants:
                    a, b = old[variant], new[variant]
                    expected = case["results"][variant]
                    assert a["brief"] == b["brief"] == expected["brief"]
                    assert a["matched"] == expected["matched"]
                    if group == "fresh":
                        name = "fresh" if suffix == "audit" else suffix
                        groups[name].append((game, variant, a, b))
                    elif suffix == "audit":
                        groups[group].append((game, variant, a, b))
                    else:
                        # Repeated originals and layout controls count once.
                        assert b["matched"] == reports["audit"][1]["cases"][game]["results"][variant]["matched"]

    for group in grader["REWRITES"]:
        before, after = reports[group]
        for report in (before, after):
            grader["check_rewrites"](group, report, reference)
        assert before["cases"].keys() == archive[group]["cases"].keys()
        for game, case in archive[group]["cases"].items():
            old, new = (r["cases"][game]["trials"] for r in (before, after))
            for i, (a, b) in enumerate(zip(old, new, strict=True)):
                assert a["matched"] == case["trials"][i]["matched"]
                groups[group].append((game, i, a, b))
    return groups


def pointer_cases(report, audit, briefs, plan, grader):
    tools = plan["tools"]
    assert report["judge"] == tools["pointer_audit.py"] and report["fresh"] == plan["independent"]
    assert report["audit"] == tools["audit.py"] and report["conflicts"] == tools["conflicts.py"]
    assert report["inputs"] == audit["inputs"] and report["sdk"] == audit["sdk"]
    assert report["modules"] == audit["modules"] and report["cases"].keys() == set(GAMES)
    positive, negative = {}, {}
    for game in GAMES:
        case = report["cases"][game]
        original = audit["cases"][game]
        assert case["requests"] == original["requests"] and case["moves"] == original["moves"]
        for group in ("equivalent", "incompatible"):
            texts = briefs[game][group]
            assert len(texts) == 10 and [row["brief"] for row in case[group]] == texts
        for i, row in enumerate(case["equivalent"]):
            assert row["calls"] == grader["decisions"](row)
            positive[game, i] = row
        for i, row in enumerate(case["incompatible"]):
            assert row["frame"] == 4 and row["active"] is (row["tool"] != "skip")
            assert isinstance(row["params"], dict)
            actual = [row["tool"], row["params"]]
            negative[game, i] = dict(matched=actual == ["skip", {}], frame=4,
                                     expected=["skip", {}], actual=actual)
    calls = sum(r["calls"] for r in positive.values())
    assert report["calls"] == calls + 20
    assert report["totals"]["equivalent"] == dict(attempts=20, calls=calls,
                                                 matched=sum(r["matched"] for r in positive.values()))
    assert report["totals"]["incompatible"] == dict(attempts=20, skipped=sum(r["matched"] for r in negative.values()))
    return positive, negative


def by_game(rows, summarize):
    summary = summarize(rows)
    summary["by_game"] = {}
    for game in GAMES:
        subset = [r for r in rows if r[0] == game]
        summary["by_game"][game] = dict(cases=len(subset), parent=sum(r[2]["matched"] for r in subset),
                                        trial=sum(r[3]["matched"] for r in subset))
    return summary


def paired_summary(before, after, summarize):
    rows = [(game, i, result, after[game, i]) for (game, i), result in before.items()]
    return by_game(rows, summarize)


def compare(root, benchmarks):
    previous = benchmarks / "opening-actions/grade.py"
    assert digest(previous) == GRADER
    grader = run_path(str(previous))
    plan = read(root / "registration.json")
    books, tools = plan["notebooks"], plan["tools"]
    assert books["parent"] == PARENT != books["trial"]
    assert digest(Path(__file__)) == tools["grade.py"]
    assert digest(root / "browser-freeze.json") == plan["browser"]
    assert read(root / "browser-freeze.json")["notebooks"] == books
    assert digest(root / "independent.json") == plan["independent"]
    briefs = read(root / "independent.json")
    assert briefs.keys() == set(GAMES)
    archive, reports = {}, {}
    for suffix, pin in ARCHIVE.items():
        path = benchmarks / "number-instructions" / f"trial-{suffix}.json"
        assert digest(path) == pin, suffix
        archive[suffix] = read(path)
    assert tools["audit.py"] == archive["audit"]["judge"]
    assert tools["conflicts.py"] == archive["conflicts"]["judge"]
    for suffix in (*ARCHIVE, "pointer"):
        reports[suffix] = [read(root / f"{role}-{suffix}.json") for role in ("parent", "trial")]
    for before, after in reports.values():
        assert before["notebook"] == PARENT and after["notebook"] == books["trial"]
        assert before["code"] == archive["audit"]["code"]
        assert before["cases"].keys() == after["cases"].keys()
        assert after["code"] == reports["audit"][1]["code"]

    groups = archived_openings(reports, archive, grader, tools)
    summarize = grader["summarize"]
    results = {group: summarize(rows) for group, rows in groups.items()}
    prior = [row for row in groups["blind"] if row[0] in GAMES]
    assert len(prior) == 4 and all(a["frame"] == 4 and a["actual"] == ["skip", {}] for _, _, a, _ in prior)
    recoveries = by_game(prior, summarize)
    assert reports["conflicts"][0]["cases"] == archive["conflicts"]["cases"]
    adverse = grader["conflicts"](*reports["conflicts"], archive["audit"], tools)

    parent, trial = reports["pointer"]
    old_traces, old_replies = pointer_cases(parent, reports["audit"][0], briefs, plan, grader)
    new_traces, new_replies = pointer_cases(trial, reports["audit"][1], briefs, plan, grader)
    equivalent = paired_summary(old_traces, new_traces, summarize)
    incompatible = paired_summary(old_replies, new_replies, summarize)
    results["pointer"] = equivalent
    checks = dict(retained=not any(r["lost"] for r in results.values()),
                  recovered=recoveries["trial"] >= 3 and all(v["trial"] for v in recoveries["by_game"].values()),
                  equivalent=equivalent["trial"] >= 10,
                  per_game=all(v["trial"] >= 3 for v in equivalent["by_game"].values()),
                  gain=equivalent["trial"] >= equivalent["parent"] + 4,
                  incompatible=incompatible["trial"] == 20, conflicts=not adverse["changed"])
    return dict(notebooks=books, registration=digest(root / "registration.json"), grader=GRADER, archive=ARCHIVE,
                results=results, recoveries=recoveries, incompatible=incompatible, conflicts=adverse,
                criteria=checks, passed=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    if not __debug__:
        cli.error("Enable assertions")
    source = Path(__file__).resolve()
    benchmarks = source.parents[1]
    if not (benchmarks / "opening-actions/grade.py").is_file():
        benchmarks = source.parents[3] / "sdcp-progress/benchmarks"
    report = compare(cli.parse_args().root, benchmarks)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["passed"] else 1)
