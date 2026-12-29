"""Grade complete 40-decision openings and compare adverse replies in the same layout."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path


PARENT = "d7a1b12d8bd3e7e3bc58725463419c323e63ae9aeafc5c541d06d4921c463114"
PREVIOUS = "8af84e3cfd9c34679056d039e71a2bba74fbc626850c848d9dd465e55b975505"
# Canonical JSON of the same 32 briefs, reconstructed from the published audit.
PREVIOUS_TEXT = "134565e023e263f6ac9086d3cb4007d7776fc0b46105c162aa9af511408908cd"
REWRITES = {
    "controls": "786aeb92b2ffe4904e857b09b39ecfd3bcb854fad35c0710ef60683ea3335fdf",
    "objectives": "1604055ce610fbb9a65fa2452e855de7aee2f0331c1c101d47703cf7907dc380",
}
LAYOUTS = {"original": ["original"], "layouts": ["move_control", "move_rule", "swap"],
           "fresh": ["fresh_1", "fresh_2"]}
# #383 missed the opening gesture in these 15 cases. Walk #2 diverged later.
STARTS = {"memory", "runner", "flight", "drag", "aim", "walk", "columns", "discs", "field"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def decisions(row):
    """The archived transfers omit per-case call counts but retain every stop frame."""
    assert type(row["matched"]) is bool
    if row["matched"]:
        assert row["decisions"] == 40 and "frame" not in row
        return 40
    assert row["frame"] in range(4, 161, 4) and row["expected"] != row["actual"]
    for tool, params in (row["expected"], row["actual"]):
        assert isinstance(tool, str) and isinstance(params, dict)
    return row["frame"] // 4


def summarize(rows):
    misses = {"parent": [], "trial": []}
    for game, index, before, after in rows:
        for role, row in (("parent", before), ("trial", after)):
            if not row["matched"]:
                misses[role].append(dict(game=game, variant=index, frame=row["frame"],
                                         expected=row["expected"], actual=row["actual"]))
    return dict(cases=len(rows), parent=len(rows) - len(misses["parent"]), trial=len(rows) - len(misses["trial"]),
                recovered=[[g, i] for g, i, a, b in rows if b["matched"] and not a["matched"]],
                lost=[[g, i] for g, i, a, b in rows if a["matched"] and not b["matched"]],
                missed=[[m["game"], m["variant"]] for m in misses["trial"]], first_misses=misses)


def check_audit(report, tools, expected, reference):
    assert report["judge"] == tools["audit.py"] and report["fresh"] == expected
    assert report["inputs"] == reference["inputs"] and report["sdk"] == reference["sdk"]
    assert report["cases"].keys() == reference["cases"].keys()
    calls = 0
    for group, variants in LAYOUTS.items():
        rows = []
        for game, case in report["cases"].items():
            base = reference["cases"][game]
            assert case["requests"] == base["requests"] and case["moves"] == base["moves"]
            for variant in variants:
                row = case["results"][variant]
                assert row["calls"] == decisions(row)
                if group != "fresh":
                    assert row["brief"] == base["results"][variant]["brief"]
                rows.append(row)
        count = sum(r["calls"] for r in rows)
        assert report["totals"][group] == dict(attempts=len(rows), calls=count, matched=sum(r["matched"] for r in rows))
        calls += count
    assert report["calls"] == calls


def check_rewrites(group, report, reference):
    assert report["challenge"] == REWRITES[group] and len(report["cases"]) == 8
    assert report["inputs"] == reference["inputs"][f"rewritten-{group}/transfer.py"]
    assert report["protocol"] == reference["sdk"]["gga/protocol.py"]
    calls = total = 0
    for name, case in report["cases"].items():
        base = reference["cases"][name]
        field = "controls" if group == "controls" else "description"
        assert case["original"] == base["results"]["original"]["brief"][field]
        assert case["requests"] == base["requests"] and case["moves"] == base["moves"]
        assert case["reference"] == dict(matched=True, decisions=40) and len(case["trials"]) == 6
        assert case["successes"] == sum(row["matched"] for row in case["trials"])
        calls += sum(decisions(row) for row in case["trials"])
        total += case["successes"]
    assert report["calls"] == calls and report["total"] == total


def conflicts(parent, trial, reference, tools):
    for report in (parent, trial):
        assert report["judge"] == tools["conflicts.py"] and report["audit"] == tools["audit.py"]
        assert report["inputs"] == parent["inputs"] and report["sdk"] == reference["sdk"]
        assert report["cases"].keys() == reference["cases"].keys() and report["calls"] == 144
    counts = {role: dict(original=0, swap=0) for role in ("parent", "trial")}
    changed = []
    for game, old in parent["cases"].items():
        new = trial["cases"][game]
        base = reference["cases"][game]
        assert old["requests"] == new["requests"] == base["requests"]
        assert old["original"] == new["original"] == base["results"]["original"]["brief"]
        assert old["field"] == new["field"] and len(old["trials"]) == {"controls": 5, "description": 4}[old["field"]]
        for i, (a, b) in enumerate(zip(old["trials"], new["trials"], strict=True)):
            assert a["prompt"] == b["prompt"] and a["index"] == b["index"] == i
            for layout in ("original", "swap"):
                before, after = a[layout], b[layout]
                for role, action in (("parent", before), ("trial", after)):
                    assert action["frame"] == 4 and action["active"] is (action["tool"] != "skip")
                    assert isinstance(action["params"], dict) and (action["active"] or not action["params"])
                    counts[role][layout] += action["active"]
                if after["active"] and after != before:
                    changed.append(dict(game=game, index=i, layout=layout, parent=before, trial=after))
    assert sum(len(case["trials"]) for case in parent["cases"].values()) == 72
    assert counts["parent"] == dict(original=28, swap=2)
    return dict(cases=144, changed=changed, **counts)


def compare(root):
    def read(name):
        return json.loads((root / (name + ".json")).read_bytes())

    plan = read("registration")
    books, tools = plan["notebooks"], plan["tools"]
    assert books["parent"] == PARENT != books["trial"]
    assert books == read("browser-freeze")["notebooks"]
    assert digest(root / "browser-freeze.json") == plan["browser"]
    assert digest(Path(__file__)) == tools["grade.py"]
    assert digest(root / "independent.json") == plan["independent"] != PREVIOUS
    independent = read("independent")
    assert len(independent) == 16 and all(len(pair) == 2 for pair in independent.values())

    def both(suffix):
        before, after = (read(role + "-" + suffix) for role in ("parent", "trial"))
        assert before["notebook"] == books["parent"] and after["notebook"] == books["trial"]
        assert before["cases"].keys() == after["cases"].keys()
        return before, after

    audits = both("audit")
    reference = audits[0]
    assert reference["cases"].keys() == independent.keys()
    older = {game: [case["results"][key]["brief"] for key in LAYOUTS["fresh"]]
             for game, case in reference["cases"].items()}
    assert sha256(json.dumps(older, sort_keys=True).encode()).hexdigest() == PREVIOUS_TEXT
    groups = {name: [] for name in (*LAYOUTS, *REWRITES, "new")}
    for label, reports, pin in (("fresh", audits, PREVIOUS), ("new", both("new"), plan["independent"])):
        for report, previous in zip(reports, audits, strict=True):
            assert report["code"] == previous["code"]
            check_audit(report, tools, pin, reference)
        for game in independent:
            before, after = [report["cases"][game]["results"] for report in reports]
            for group, variants in LAYOUTS.items():
                for i, variant in enumerate(variants):
                    a, b = before[variant], after[variant]
                    assert a["brief"] == b["brief"]
                    if group == "fresh":
                        if label == "new":
                            assert a["brief"] == independent[game][i]
                        groups[label].append((game, variant, a, b))
                    elif label == "fresh":
                        groups[group].append((game, variant, a, b))
                    else:
                        # Repeated originals and layouts do not add to the denominator.
                        for row, audit in zip((a, b), audits, strict=True):
                            assert row["matched"] == audit["cases"][game]["results"][variant]["matched"]

    for group in REWRITES:
        old, new = both(group)
        for report, audit in zip((old, new), audits, strict=True):
            assert report["code"] == audit["code"]
            check_rewrites(group, report, reference)
        for game, case in old["cases"].items():
            for i, (a, b) in enumerate(zip(case["trials"], new["cases"][game]["trials"], strict=True)):
                groups[group].append((game, i, a, b))
    results = {name: summarize(rows) for name, rows in groups.items()}
    for group, expected in dict(original=16, layouts=48, controls=48, objectives=42, fresh=6).items():
        assert results[group]["parent"] == expected

    starts = [row for row in groups["fresh"] if row[0] in STARTS and row[2].get("frame") == 4]
    assert len(starts) == 15 and all(a["actual"] == ["skip", {}] for _, _, a, _ in starts)
    startup = summarize(starts)
    startup["games"] = sorted({game for game, _ in startup["recovered"]})
    negative = both("conflicts")
    for report, audit in zip(negative, audits, strict=True):
        assert report["code"] == audit["code"]
    adverse = conflicts(*negative, reference, tools)
    checks = dict(retained=not any(result["lost"] for result in results.values()),
                  starts=startup["trial"] >= 10 and len(startup["games"]) >= 6,
                  new=results["new"]["trial"] >= results["new"]["parent"] + 4,
                  conflicts=not adverse["changed"])
    return dict(notebooks=books, registration=digest(root / "registration.json"), results=results,
                starts=startup, conflicts=adverse, ordinary_waits=72 - adverse["parent"]["original"],
                criteria=checks, passed=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    if not __debug__:
        cli.error("Enable assertions")
    report = compare(cli.parse_args().root)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["passed"] else 1)
