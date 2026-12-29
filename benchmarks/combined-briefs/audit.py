"""Compare 40 recorded organizer replies per opening, stopping on the first change."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
from statistics import median
import sys
import tarfile
from tempfile import TemporaryDirectory


INPUTS = {
    "rewritten-controls/openings.tar.xz": "0f0df44689ccfc47dd57b855a30b0a6d2bdffe2d08efa9d11e119dcbf5e15ec5",
    "rewritten-controls/transfer.py": "181f93a0393e7bf5b56aa2485ce75b52efab6f56b1d8459a51220acb50b47d38",
    "rewritten-objectives/openings.tar.xz": "9198e966830142ae2f0eeaf5166087323f6d73d0891528c79227eced85c22389",
    "rewritten-objectives/transfer.py": "339e7b34513b03be06c64b08826f327d9ea79835f35019b79e261fdc9cf54134",
    "submission-output/compact-policy-sources/notebook_imports.py": "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7",
    "notebook-receipts/replay.py": "68f60c7ce9a437c2d1e52ed19d855fcaa0f18a4bdfe6fa375ebaa9a4212d127b",
    "disc-captures/proof.py": "091df0a640430ff56885922a2030b606102ba4e2c74e6b7974c0411b382b7e25",
    "unfamiliar-paddle/camera_replay.py": "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb",
}
SDK = {
    "gga/protocol.py": "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6",
    "kaggle_evaluation/core/relay.py": "e86bc7173bb89abc74b927a4c1f81ecc0e13ad2768569ac6ef67eeeafca30358",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def layouts(description, controls):
    # Split only at sentence ends. A multiline control map stays intact.
    first, *rest = re.split(r"(?<=[.!?]) ", controls, maxsplit=1)
    *before, last = re.split(r"(?<=[.!?]) ", description)
    return {
        "original": dict(description=description, controls=controls),
        "move_control": dict(description=first + " " + description, controls=" ".join(rest)),
        "move_rule": dict(description=" ".join(before), controls=controls + " " + last),
        "swap": dict(description=controls, controls=description),
    }


def latency(times):
    ordered = sorted(times)
    return dict(calls=len(times), median_ms=median(times), p95_ms=ordered[(95 * len(times) - 1) // 100],
                max_ms=ordered[-1])


def audit(benchmarks, kit, notebook, fresh):
    for root, pins in ((benchmarks, INPUTS), (kit, SDK)):
        for path, expected in pins.items():
            assert digest(root / path) == expected, path
    readers = [run_path(str(benchmarks / group / "transfer.py"))
               for group in ("rewritten-controls", "rewritten-objectives")]
    names = {name for reader in readers for name in reader["CASES"]}
    assert len(names) == 16
    extra = json.loads(fresh.read_bytes()) if fresh else {}
    if fresh:
        assert extra.keys() == names
        for pair in extra.values():
            assert isinstance(pair, list) and len(pair) == 2 and pair[0] != pair[1]
            for brief in pair:
                assert brief.keys() == {"description", "controls"}
                assert all(isinstance(s, str) for s in brief.values()) and any(s.strip() for s in brief.values())

    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](notebook, benchmarks / readers[0]["CELL_READER"], stage)
    sys.path[:0] = [str(stage), str(kit)]
    source = ["".join(c["source"]) for c in json.loads(notebook.read_bytes())["cells"] if c["cell_type"] == "code"]
    helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](source[-2])
    assert len(helpers) == 8 and len(source) == len(modules) + 2
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    evaluate = readers[0]["evaluate"]
    cases, timings = {}, []
    for reader in readers:
        folder = Path(reader["__file__"]).parent
        with tarfile.open(folder / "openings.tar.xz") as archive:
            archive.extractall(stage / folder.name, filter="data")
        for name in reader["CASES"]:
            opening = stage / folder.name / "openings" / name
            packets, requests, moves = reader["recorded"](name, opening, camera)
            info = packets[0][0]["info"]
            briefs = layouts(info["description"], info["controls"])
            for i, brief in enumerate(extra.get(name, []), 1):
                assert brief not in briefs.values(), name
                briefs[f"fresh_{i}"] = brief
            results = {}
            for label, brief in briefs.items():
                # The controls referee deep-copies each packet and replaces only controls.
                stream = [(dict(raw, info=dict(raw["info"], description=brief["description"])), tools, expected)
                          for raw, tools, expected in packets]
                result, times = evaluate(stream, brief["controls"])
                results[label] = dict(brief=brief, **result, **latency(times))
                timings.extend(times)
            cases[name] = dict(requests=requests, moves=moves, results=results)
            print(name, [label for label, r in results.items() if not r["matched"]], flush=True)

    totals = {}
    groups = dict(original=["original"], layouts=["move_control", "move_rule", "swap"])
    if fresh:
        groups["fresh"] = ["fresh_1", "fresh_2"]
    for group, labels in groups.items():
        rows = [case["results"][label] for case in cases.values() for label in labels]
        totals[group] = dict(matched=sum(r["matched"] for r in rows), attempts=len(rows),
                             calls=sum(r["calls"] for r in rows))
    loaded = receipts["loaded_files"](stage, modules, kit)
    return dict(notebook=digest(notebook), code=sha256(json.dumps(source).encode()).hexdigest(),
                judge=digest(Path(__file__)), fresh=digest(fresh) if fresh else None, inputs=INPUTS, sdk=SDK,
                modules=modules, helpers=helpers, loaded=loaded, cases=cases, totals=totals, **latency(timings))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("benchmarks", "kit", "notebook", "output", "--fresh"):
        cli.add_argument(arg, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run Python -I -B with assertions enabled")
    with TemporaryDirectory() as folder, chdir(folder):
        report = audit(args.benchmarks, args.kit, args.notebook, args.fresh)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)
    print(report["totals"], report["p95_ms"])
