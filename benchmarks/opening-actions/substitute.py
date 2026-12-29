"""Identify which input substitution restores a missed opening, after scoring."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def read(path):
    return json.loads(path.read_bytes())


def run(source, benchmarks, kit, book):
    trial = read(source / "trial-new.json")
    results = read(source / "results.json")
    judge = benchmarks / "combined-briefs/audit.py"
    assert trial["notebook"] == sha256(book.read_bytes()).hexdigest() == results["notebooks"]["trial"]
    assert trial["judge"] == sha256(judge.read_bytes()).hexdigest()
    rows = {(name, key): [] for name, key in results["results"]["new"]["missed"]}
    calls = 0
    for field in ("controls", "description"):
        examples = {}
        for name, game in trial["cases"].items():
            outcomes = game["results"]
            original = outcomes["original"]["brief"]
            examples[name] = []
            for variant in ("fresh_1", "fresh_2"):
                alternate = outcomes[variant]["brief"].copy()
                alternate[field] = original[field]
                examples[name].append(alternate)
        with TemporaryDirectory() as scratch:
            path = Path(scratch)
            inputs = path / "inputs.json"
            inputs.write_text(json.dumps(examples, indent=2) + "\n")
            output = path / "audit.json"
            subprocess.run([sys.executable, "-I", "-B", judge, benchmarks, kit, book, output,
                            "--fresh", inputs], check=True, stdout=sys.stderr)
            audit = read(output)
            assert audit["fresh"] == sha256(inputs.read_bytes()).hexdigest()
        assert audit["notebook"] == trial["notebook"] and audit["judge"] == trial["judge"]
        for (name, variant), matches in rows.items():
            case = audit["cases"][name]
            assert case["moves"] == trial["cases"][name]["moves"]
            assert case["requests"] == trial["cases"][name]["requests"]
            entry = case["results"][variant]
            assert entry["brief"] == examples[name][int(variant[-1]) - 1]
            calls += entry["calls"]
            if entry["matched"]:
                assert entry["calls"] == 40
                matches.append(field)
    buckets = {"controls": [], "description": [], "either": [], "neither": []}
    for pair, matches in rows.items():
        if len(matches) == 2:
            buckets["either"].append(pair)
        elif matches:
            buckets[matches[0]].append(pair)
        else:
            buckets["neither"].append(pair)
    return dict(notebook=trial["notebook"], judge=trial["judge"], missed=len(rows),
                calls=calls, recovered_by_restoring=buckets)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("source", "benchmarks", "kit", "book"):
        parser.add_argument(key, type=lambda name: Path(name).resolve())
    args = parser.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        parser.error("Run with Python -I -B and assertions enabled")
    print(json.dumps(run(args.source, args.benchmarks, args.kit, args.book), indent=2))
