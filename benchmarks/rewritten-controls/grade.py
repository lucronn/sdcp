"""Compare all first divergences. Pick browser cases from the parent report alone."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x") as out:
        print(json.dumps(data, indent=2, allow_nan=False), file=out)


def grade(folder):
    plan = read(folder / "registration.json")
    instructions = folder / "controls.json"
    assert sha256(instructions.read_bytes()).hexdigest() == plan["challenge"]
    prompts = read(instructions)
    old, new = [read(folder / (role + ".json")) for role in ("parent", "revised")]
    assert old["notebook"] == plan["parent"] and new["notebook"] == plan["trial"]
    assert old["challenge"] == new["challenge"] == plan["challenge"]
    assert old["inputs"] == new["inputs"] == plan["referee"]
    assert old["protocol"] == new["protocol"] == plan["protocol"]
    assert old["cases"].keys() == new["cases"].keys() == prompts.keys()
    assert len(prompts) == 8
    browser, cases = {}, {}
    gained = lost = total = baseline = 0
    for name, before in old["cases"].items():
        after = new["cases"][name]
        assert before["requests"] == after["requests"] == plan["requests"][name]
        assert before["reference"] == after["reference"] == dict(matched=True, decisions=40)
        assert before["original"] == after["original"]
        a, b = before["trials"], after["trials"]
        assert len(a) == len(b) == len(prompts[name]) == 6
        previous = {i for i, r in enumerate(a) if r["matched"]}
        current = {i for i, r in enumerate(b) if r["matched"]}
        missed = sorted(set(range(6)) - previous)
        if name in ("memory", "flight", "drag", "aim"):
            index = missed[0] if missed else 0
            browser[name] = dict(index=index, controls=prompts[name][index])
        gained += len(current - previous)
        lost += len(previous - current)
        total += len(current)
        baseline += len(previous)
        cases[name] = dict(previous=len(previous), revised=len(current),
                           recovered=sorted(current - previous), lost=sorted(previous - current))
    assert baseline == old["total"] and total == new["total"]
    families = sum(bool(case["recovered"]) for case in cases.values())
    passed = (total >= 38 and gained >= 12 and families >= 4 and not lost
              and all(case['revised'] >= 3 for case in cases.values()))
    report = dict(previous=baseline, revised=total, gained=gained, lost=lost,
                  improved_families=families, passed=passed, cases=cases)
    save(folder / "transfer.json", report)
    save(folder / "browser.json", browser)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    if not __debug__:
        cli.error("Enable assertions")
    result = grade(cli.parse_args().folder)
    print(result)
    raise SystemExit(0 if result["passed"] else 1)
