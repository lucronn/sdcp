"""Score three writers' 40-action openings and retain every prior success by identity."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


PUZZLES = {"slide", "line", "numbers"}
ARCHIVE = {
    "opening-actions/grade.py": "fa72bb465ee59e9a275ad8de341d358012a551632d7120b2ddb4d892e1fa22da",
    "opening-actions/results.json": "3b7edcd444515f12ff436865e5f3fa621bb1c524bb1448a674be41295605535b",
    "combined-briefs/independent.json": "8af84e3cfd9c34679056d039e71a2bba74fbc626850c848d9dd465e55b975505",
    "opening-actions/independent.json": "0db7567a29611d3954fef43bbe11c660093d83deb66ef1938cbad8dc70cb5452",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def archive_losses(groups, previous):
    """Reconstruct both published win sets, including gains unique to the #384 trial."""
    losses = {}
    for name, result in previous["results"].items():
        rows = groups[name]
        cases = {(game, label) for game, label, _, _ in rows}
        assert len(cases) == len(rows) == result["cases"]
        trial = cases.difference(map(tuple, result["missed"]))
        parent = trial.difference(map(tuple, result["recovered"])).union(map(tuple, result["lost"]))
        assert len(parent) == result["parent"] and len(trial) == result["trial"]
        assert parent == {(game, label) for game, label, old, _ in rows if old["matched"]}, name
        current = {(game, label) for game, label, _, new in rows if new["matched"]}
        missing = (parent | trial) - current
        if missing:
            losses[name] = sorted(missing)
    return losses


def compare(root, benchmarks):
    for path, pin in ARCHIVE.items():
        assert digest(benchmarks / path) == pin, path
    grader = run_path(str(benchmarks / "opening-actions/grade.py"))
    previous = read(benchmarks / "opening-actions/results.json")
    plan = read(root / "registration.json")
    books, tools = plan["notebooks"], plan["tools"]
    assert books["parent"] == grader["PARENT"] == previous["notebooks"]["parent"]
    assert books["trial"] != books["parent"]
    assert digest(Path(__file__)) == tools["grade.py"]
    assert digest(root / "browser-freeze.json") == plan["browser"]
    assert read(root / "browser-freeze.json")["notebooks"] == books
    assert digest(root / "independent.json") == plan["independent"]
    assert plan["independent"] not in ARCHIVE.values()

    def both(suffix):
        old, new = (read(root / f"{role}-{suffix}.json") for role in ("parent", "trial"))
        assert old["notebook"] == books["parent"] and new["notebook"] == books["trial"]
        assert old["cases"].keys() == new["cases"].keys()
        return old, new

    audits = both("audit")
    reference = audits[0]
    layouts = grader["LAYOUTS"]
    writers = {
        "fresh": (audits, benchmarks / "combined-briefs/independent.json"),
        "new": (both("new"), benchmarks / "opening-actions/independent.json"),
        "blind": (both("blind"), root / "independent.json"),
    }
    groups = {name: [] for name in (*layouts, *grader["REWRITES"], "new", "blind")}
    for name, (reports, path) in writers.items():
        briefs = read(path)
        assert len(briefs) == 16 and briefs.keys() == reference["cases"].keys()
        for report, audit in zip(reports, audits, strict=True):
            assert report["code"] == audit["code"]
            grader["check_audit"](report, tools, digest(path), reference)
        for game, pair in briefs.items():
            assert len(pair) == 2
            old, new = (report["cases"][game]["results"] for report in reports)
            for i, variant in enumerate(layouts["fresh"]):
                a, b = old[variant], new[variant]
                assert a["brief"] == b["brief"] == pair[i]
                groups[name].append((game, variant, a, b))
            # The same originals and layout changes are replayed three times. Count once.
            for group in ("original", "layouts"):
                for variant in layouts[group]:
                    if name == "fresh":
                        groups[group].append((game, variant, old[variant], new[variant]))
                    else:
                        for report, audit in zip(reports, audits, strict=True):
                            row = report["cases"][game]["results"][variant]
                            assert row["matched"] == audit["cases"][game]["results"][variant]["matched"]

    for group in grader["REWRITES"]:
        old, new = both(group)
        for report, audit in zip((old, new), audits, strict=True):
            assert report["code"] == audit["code"]
            grader["check_rewrites"](group, report, reference)
        for game, case in old["cases"].items():
            for i, (a, b) in enumerate(zip(case["trials"], new["cases"][game]["trials"], strict=True)):
                groups[group].append((game, i, a, b))

    negative = both("conflicts")
    for report, audit in zip(negative, audits, strict=True):
        assert report["code"] == audit["code"]
    adverse = grader["conflicts"](*negative, reference, tools)
    losses = archive_losses(groups, previous)
    summarize = grader["summarize"]
    results = {name: summarize(rows) for name, rows in groups.items()}
    puzzles = {name: summarize([row for row in groups[name] if row[0] in PUZZLES]) for name in writers}
    assert all(result["cases"] == 6 for result in puzzles.values())
    assert puzzles["new"]["parent"] == 0
    blind = results["blind"]
    checks = dict(retained=not losses and not blind["lost"],
                  recovered=puzzles["new"]["trial"] == 6,
                  puzzles=puzzles["fresh"]["trial"] + puzzles["new"]["trial"] >= 10,
                  blind=blind["trial"] >= blind["parent"] + 4,
                  blind_puzzles=puzzles["blind"]["trial"] >= puzzles["blind"]["parent"] + 2,
                  conflicts=not adverse["changed"])
    return dict(notebooks=books, registration=digest(root / "registration.json"), archive=ARCHIVE,
                results=results, puzzles=puzzles, archive_losses=losses, conflicts=adverse,
                ordinary_waits=72 - adverse["parent"]["original"], criteria=checks, passed=all(checks.values()))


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
