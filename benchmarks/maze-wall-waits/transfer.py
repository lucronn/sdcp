"""Require verified held-out wins plus clean sample controls before changing releases."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys


check = run_path(str(Path(__file__).with_name("compare.py")))
read, digest = check["read"], check["digest"]


def samples(bench, root, player, count):
    report = read(root / "sample.json")
    baseline = read(bench / "round-entry/monochrome/sample.json")
    assert report["control_archive"] == baseline["control_archive"]
    assert report["runs"]["scored_copy"] == baseline["runs"]["scored_copy"]
    run = report["runs"]["challenger"]
    assert run["notebook"] == player
    games = report["comparison"]
    assert games.keys() == baseline["comparison"].keys() == run["relay_ms"].keys()
    assert len(games) == count
    for name, pair in games.items():
        control = baseline["comparison"][name]["installed"]
        trial = pair["trial"]
        timing = run["relay_ms"][name]
        assert pair["installed"] == control
        assert trial["turns"] == timing["count"] == timing["receipts"] + 1 == 149
        assert trial["seed"] == control["seed"]
        match = (trial == control and control["clean"] and control["value"] is not None
                 and bool(control["unit"]) and pair["matching_pictures"] == pair["matching_controls"] == 149)
        assert match == pair["qualifies"]
    passed = all(g["qualifies"] for g in games.values()) and run["input_timeouts"] == 0
    assert report["passed"] == passed
    return dict(passed=passed, report=digest(root / "sample.json"),
                replies=sum(t["count"] for t in run["relay_ms"].values()),
                receipts=sum(t["receipts"] for t in run["relay_ms"].values()),
                maximum_ms=max(t["maximum"] for t in run["relay_ms"].values()))


def select(bench, root):
    discovery = check["compare"](bench, root)
    assert discovery == read(root / "discovery.json") and discovery["transfer"]
    lock, audit = check["registered"](bench, root)
    policy = lock["transfer"]
    circuit = samples(bench, root, lock["notebooks"]["trial"], policy["samples"])
    pairs, layouts = [], set()
    for i, entry in enumerate(discovery["pairs"]):
        runs, rows = {}, {}
        pair = dict(entry, runs=runs)
        for role in entry["order"]:
            name = f"pair{i}-{role}"
            for attempt in (name, name + "-retry"):
                summary, turns = audit["ledger"](bench, root, attempt, lock["notebooks"][role],
                                                  entry["day"], entry["salt"], policy["seconds"])
                runs[attempt] = summary
                if not summary["missing"]:
                    assert summary["turns"] == policy["decisions"] and summary["receipts"] == policy["receipts"]
                    rows[role] = turns
                    pair[role] = summary["score"]
                    break
        if len(rows) == 2:
            change = check["fork"](rows["parent"], rows["trial"])
            assert not change or "picture_mismatch" not in change
            pair["first_change"] = change
            pair["delta"] = pair["trial"] - pair["parent"]
            pictured = next(row for row in rows["parent"] if row.get("maze_tiles"))
            layout = "".join("#" if cell == "#" else "." for cell in pictured["maze_tiles"])
            layouts.add(layout)
        pairs.append(pair)
    deltas = [p["delta"] for p in pairs if "delta" in p]
    wins = sum(delta > 0 for delta in deltas)
    losses = sum(delta < 0 for delta in deltas)
    ties = deltas.count(0)
    passed = (len(deltas) == len(layouts) == policy["pairs"] and circuit["passed"]
              and wins >= policy["wins"] and losses <= policy["losses"])
    chosen = "trial" if passed else "parent"
    return dict(discovery=digest(root / "discovery.json"), samples=circuit, pairs=pairs,
                layouts=len(layouts), wins=wins, losses=losses, ties=ties, selected=chosen,
                notebook=lock["notebooks"][chosen])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("bench", type=Path)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    print(json.dumps(select(args.bench, args.root), indent=2, allow_nan=False))
