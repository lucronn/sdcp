"""Check the two original native crossing pairs, installed tests and stock games."""

from argparse import ArgumentParser
import json
from pathlib import Path
import runpy

from referee import score

HERE = Path(__file__).resolve().parent


def measure(root, study):
    builds = json.loads((study / "builds.json").read_bytes())
    counts = json.loads((study / "practice.json").read_bytes())["test_counts"]
    games = {}
    for case in ("a", "b"):
        directory = root / case / "cameras"
        results = {role: score(directory / role, build["notebook"]) for role, build in builds.items()}
        original = json.loads((directory / "pair.json").read_bytes())
        assert results == original["players"]
        old, new = results["release"], results["trial"]
        assert old["seed"] == new["seed"] and old["opening"] == new["opening"]
        assert original["passed"] == (old["clean"] and new["clean"] and bool(new["crossings"]))
        games[case] = results
    checker = HERE.parent / "three-in-a-row/check_compatibility.py"
    stock = runpy.run_path(str(checker))["check"](root / "stock", study, counts)
    assert stock == json.loads((root / "stock/comparison.json").read_bytes())
    improved = sum(len(p["trial"]["crossings"]) - len(p["release"]["crossings"]) for p in games.values()) > 0
    gameplay = all(p["release"]["clean"] and p["trial"]["clean"] and p["trial"]["crossings"]
                   for p in games.values()) and improved
    return {"games": games, "stock": stock, "passed": gameplay and stock["passed"]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--study", type=Path, default=HERE)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    measured = measure(args.root, args.study)
    if args.check:
        assert measured == json.loads(args.check.read_bytes())
        print("The original games, save files and installed tests reproduce the native report.")
    else:
        print(json.dumps(measured, indent=2))
