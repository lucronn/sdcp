"""Recheck every earlier 40-action match and all waits on the first pointer writing."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


FIRST = "b01dce4d62dc1ec671dc394022207e1cb6b8fa4d4067170546a2e62d96e84991"
# The four hashes in first-reading.md and the source reports for the older openings.
PUBLISHED = {
    "results": "6a652d80e4a1410cbcc5abbac1c6123760b0e4397d5bf9408243813c8774876a",
    "parent-pointer": "1a500999cf25b6ca41972ad00ba7c6ca5bbf7d7f87c078fe805b7fab81471eab",
    "trial-pointer": "7e5a3338ef079fa8bf9c9d60fa664a301d380e268111396c18d4cd0d83d8007f",
    "registration": "1ea5b9b8065b9870fdcc66c73a17ad9d694db887e6b546c1cd5378f5368e96bb",
    "trial-audit": "b5e8a05725edd6050756ccd556397c38783d45957dc833fa44683b0c606b47d4",
    "trial-new": "57856ccaedd19dd39ef5429000eea7044d507e5a2717852ec25190aff825eaf9",
    "trial-blind": "ffabdbad41b08375bea8e67f3f84c985be71ca3fd0d3ab1a9d8898f5f4408aa4",
    "trial-controls": "56ab106ac50b067a7e8cccfefb12ddf0c3bacaa416debcdbd3ac974c15eafad5",
    "trial-objectives": "fb7e0fe16475939dc138e3e15553d6007f71a748988ffb331db9c207251708e1",
    "trial-conflicts": "9787837b46b020b180c12e1338a5a58cdccb6ed5141ec51c0ae8a1bab1ff6b49",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def judge(name, pin):
    siblings = Path(__file__).resolve().parents[1]
    path = siblings / name / "grade.py"
    if not path.is_file():
        path = siblings / ("kaggle_" + name.replace("-", "_")) / "grade.py"
    assert digest(path) == pin, name
    return run_path(str(path))


def compare(first, revision):
    for name, pin in PUBLISHED.items():
        assert digest(first / f"{name}.json") == pin, name
    plan = json.loads((first / "registration.json").read_bytes())
    tools = plan["tools"]
    roles = judge("pointer-roles", tools["grade.py"])
    grader = judge("opening-actions", roles["GRADER"])
    read = roles["read"]
    published = read(first / "results.json")
    assert published["notebooks"] == plan["notebooks"] == dict(parent=roles["PARENT"], trial=FIRST)
    assert published["registration"] == PUBLISHED["registration"]
    assert digest(first / "independent.json") == plan["independent"]
    briefs = read(first / "independent.json")

    archive, pairs, hashes = {}, {}, {}
    for key in (*roles["ARCHIVE"], "pointer"):
        archive[key] = read(first / f"trial-{key}.json")
        path = revision / ("trial-previous.json" if key == "pointer" else f"trial-{key}.json")
        hashes[path.name] = digest(path)
        pairs[key] = archive[key], read(path)
    original, candidate = pairs["audit"]
    for old, new in pairs.values():
        assert old["notebook"] == FIRST and old["code"] == original["code"]
        assert new["notebook"] == candidate["notebook"] and new["code"] == candidate["code"]
        assert old["cases"].keys() == new["cases"].keys()
        if "modules" in old:
            assert new["modules"] == candidate["modules"]
    # Development runs precede registration. A registered replay must bind the same tools.
    registration = revision / "registration.json"
    if registration.is_file():
        current = read(registration)
        assert current["notebooks"] == dict(parent=roles["PARENT"], trial=candidate["notebook"])
        assert current["independent"] != plan["independent"]
        for name in ("grade.py", "audit.py", "conflicts.py", "pointer_audit.py"):
            assert current["tools"][name] == tools[name], name
        if "retention.py" in current["tools"]:
            assert digest(Path(__file__)) == current["tools"]["retention.py"]

    groups = roles["archived_openings"](pairs, archive, grader, tools)
    summarize = grader["summarize"]
    results = {name: summarize(rows) for name, rows in groups.items()}
    adverse = grader["conflicts"](*pairs["conflicts"], original, tools)
    for name, result in results.items():
        reference = published["results"][name]
        assert result["parent"] == reference["trial"]
        assert result["first_misses"]["parent"] == reference["first_misses"]["trial"]

    # The published report uses #385 as its baseline. Verify that pairing first,
    # then score the revision against the five completed first-trial traces.
    parent = read(first / "parent-pointer.json")
    assert parent["notebook"] == roles["PARENT"]
    for game in roles["GAMES"]:
        assert parent["cases"][game]["requests"] == original["cases"][game]["requests"]
    traces, waits = roles["pointer_cases"](pairs["pointer"][0], original, briefs, plan, grader)
    base, base_waits = roles["pointer_cases"](parent, parent, briefs, plan, grader)
    paired = roles["paired_summary"]
    assert paired(base, traces, summarize) == published["results"]["pointer"]
    assert paired(base_waits, waits, summarize) == published["incompatible"]
    revised, replies = roles["pointer_cases"](pairs["pointer"][1], candidate, briefs, plan, grader)
    previous = paired(traces, revised, summarize)
    incompatible = paired(waits, replies, summarize)
    assert previous["parent"] == 5 and incompatible["parent"] == 20
    results["previous"] = previous
    checks = dict(retained=not any(result["lost"] for result in results.values()),
                  waits=incompatible["trial"] == 20, conflicts=not adverse["changed"])
    return dict(first=FIRST, revision=candidate["notebook"], published=PUBLISHED, reports=hashes,
                results=results, incompatible=incompatible, conflicts=adverse,
                criteria=checks, passed=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("first", type=Path)
    cli.add_argument("revision", type=Path)
    if not __debug__:
        cli.error("Enable assertions")
    args = cli.parse_args()
    report = compare(args.first, args.revision)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["passed"] else 1)
