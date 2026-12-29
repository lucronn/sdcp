"""Score complete matching openings and compare the exact first actions on conflicts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def compare(root):
    def read(name):
        return json.loads((root / (name + ".json")).read_bytes())

    plan = read("registration")
    books = plan["notebooks"]
    assert books == read("browser-freeze")["notebooks"]
    assert digest(root / "browser-freeze.json") == plan["browser"]
    assert digest(root / "independent.json") == plan["independent"]
    assert digest(Path(__file__)) == plan["tools"]["grade.py"]
    independent = read("independent")

    def both(suffix):
        before, after = (read(role + suffix) for role in ("parent", "trial"))
        assert before["notebook"] == books["parent"] and after["notebook"] == books["trial"]
        assert before["cases"].keys() == after["cases"].keys()
        return before, after

    before, after = both("-audit")
    assert before["judge"] == after["judge"] == plan["tools"]["audit.py"]
    assert before["fresh"] == after["fresh"] == plan["independent"]
    assert before["inputs"] == after["inputs"] and before["sdk"] == after["sdk"]
    assert len(before["cases"]) == len(independent) == 16
    labels = {"original": ["original"], "layouts": ["move_control", "move_rule", "swap"],
              "fresh": ["fresh_1", "fresh_2"]}
    groups = {group: [] for group in (*labels, "controls", "objectives")}
    for game, old in before["cases"].items():
        new = after["cases"][game]
        assert old["requests"] == new["requests"] and old["moves"] == new["moves"]
        for group, variants in labels.items():
            for i, variant in enumerate(variants):
                a, b = old["results"][variant], new["results"][variant]
                assert a["brief"] == b["brief"]
                if group == "fresh":
                    assert b["brief"] == independent[game][i]
                for side in (a, b):
                    assert side["calls"] == (40 if side["matched"] else side["frame"] // 4)
                groups[group].append((game, variant, a["matched"], b["matched"]))

    for group in ("controls", "objectives"):
        old, new = both("-" + group)
        assert len(old["cases"]) == 8 and old["challenge"] == new["challenge"]
        assert old["inputs"] == new["inputs"] and old["protocol"] == new["protocol"]
        for name, case in old["cases"].items():
            other = new["cases"][name]
            assert other["reference"] == case["reference"] == dict(matched=True, decisions=40)
            assert other["requests"] == case["requests"] == before["cases"][name]["requests"]
            assert len(case["trials"]) == 6
            for i, (a, b) in enumerate(zip(case["trials"], other["trials"], strict=True)):
                groups[group].append((name, i, a["matched"], b["matched"]))

    results = {}
    for group, rows in groups.items():
        results[group] = dict(cases=len(rows), parent=sum(a for _, _, a, _ in rows),
                              trial=sum(b for _, _, _, b in rows),
                              recovered=[[name, i] for name, i, a, b in rows if b and not a],
                              lost=[[name, i] for name, i, a, b in rows if a and not b],
                              missed=[[name, i] for name, i, _, b in rows if not b])

    old, new = both("-conflicts")
    assert old["judge"] == new["judge"] == plan["tools"]["conflicts.py"]
    assert old["inputs"] == new["inputs"] and old["calls"] == new["calls"] == 144
    changed, swaps, waits = [], [], 0
    for game, case in old["cases"].items():
        current = new["cases"][game]
        assert case["requests"] == current["requests"] == before["cases"][game]["requests"]
        for a, b in zip(case["trials"], current["trials"], strict=True):
            assert a["prompt"] == b["prompt"] and a["index"] == b["index"]
            original = a["original"]
            waits += not original["active"]
            for variant in ("original", "swap"):
                action = b[variant]
                if action["active"] and action != original:
                    changed.append([game, a["index"], variant])
                if variant == "swap" and action["active"] and not a[variant]["active"]:
                    swaps.append([game, a["index"]])
    assert waits == 44
    layouts = results["layouts"]
    wording = ("controls", "objectives")
    recovered = sorted({name for name, _ in layouts["recovered"]})
    assert sum(results[g]["parent"] for g in wording) == 80
    checks = dict(original=results["original"]["trial"] == 16,
                  retained=not any(results[g]["lost"] for g in ("layouts", *wording)),
                  layouts=layouts["trial"] >= 40 and len(recovered) >= 4,
                  wording=sum(results[g]["trial"] for g in wording) >= 86,
                  fresh=results["fresh"]["trial"] > results["fresh"]["parent"],
                  conflicts=new["passed"] and not changed)
    return dict(notebooks=books, registration=digest(root / "registration.json"),
                results=results, improved_layout_games=recovered, ordinary_waits=waits,
                different_from_ordinary=changed, activated_after_swap=swaps,
                criteria=checks, passed=all(checks.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    if not __debug__:
        cli.error("Enable assertions")
    report = compare(cli.parse_args().root)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] else 1)
