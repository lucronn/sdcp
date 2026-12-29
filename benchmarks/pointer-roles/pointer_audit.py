"""Replay equivalent pointer briefs to first divergence and conflicts for one decision."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory


AUDIT = "9d83e83a6684af582f169b0732a1f3be0677ba1188c1a84de8020a8f386869f1"
CONFLICTS = "b919c72b437120a94e95940462ca7ef5bbbf03c8f6c12e5a7585d3dd6a05fa78"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_briefs(path):
    """The paired grade requires ten per group. Short samples can exercise the reader."""
    briefs = json.loads(path.read_bytes())
    assert briefs.keys() == {"drag", "aim"}
    for groups in briefs.values():
        assert groups.keys() == {"equivalent", "incompatible"}
        for rows in groups.values():
            assert isinstance(rows, list) and 1 <= len(rows) <= 10
            for brief in rows:
                assert brief.keys() == {"controls", "description"}
                assert all(isinstance(s, str) for s in brief.values()) and any(s.strip() for s in brief.values())
    return briefs


def audit(benchmarks, kit, notebook, fresh):
    briefs = read_briefs(fresh)
    previous = benchmarks / "combined-briefs"
    assert digest(previous / "audit.py") == AUDIT and digest(previous / "conflicts.py") == CONFLICTS
    readers = run_path(str(previous / "audit.py"))
    first_reply = run_path(str(previous / "conflicts.py"))["first_reply"]
    for root, pins in ((benchmarks, readers["INPUTS"]), (kit, readers["SDK"])):
        for path, expected in pins.items():
            assert digest(root / path) == expected, path

    stage = Path.cwd()
    controls = benchmarks / "rewritten-controls"
    transfer = run_path(str(controls / "transfer.py"))
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](notebook, benchmarks / transfer["CELL_READER"], stage)
    sys.path[:0] = [str(stage), str(kit)]
    cells = json.loads(notebook.read_bytes())["cells"]
    code = ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]
    helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(helpers) == 8 and len(code) == len(modules) + 2
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    with tarfile.open(controls / "openings.tar.xz") as archive:
        archive.extractall(stage, filter="data")

    cases, timings = {}, []
    for game, groups in briefs.items():
        packets, wire, moves = transfer["recorded"](game, stage / "openings" / game, camera)
        equivalent, incompatible = [], []
        for brief in groups["equivalent"]:
            # The archived evaluator deep-copies each packet, applies controls and
            # validates the exact action against the recorded tool and parameters.
            stream = [(dict(raw, info=dict(raw["info"], description=brief["description"])), tools, expected)
                      for raw, tools, expected in packets]
            result, times = transfer["evaluate"](stream, brief["controls"])
            equivalent.append(dict(brief=brief, **result, **readers["latency"](times)))
            timings.extend(times)
        for brief in groups["incompatible"]:
            reply, ms = first_reply(transfer["evaluate"], packets[0], brief)
            incompatible.append(dict(brief=brief, **reply, ms=ms))
            timings.append(ms)
        cases[game] = dict(requests=wire, moves=moves, equivalent=equivalent, incompatible=incompatible)

    positives = [row for case in cases.values() for row in case["equivalent"]]
    negatives = [row for case in cases.values() for row in case["incompatible"]]
    totals = dict(equivalent=dict(attempts=len(positives), matched=sum(r["matched"] for r in positives),
                                  calls=sum(r["calls"] for r in positives)),
                  incompatible=dict(attempts=len(negatives), skipped=sum(not r["active"] for r in negatives)))
    loaded = receipts["loaded_files"](stage, modules, kit)
    return dict(notebook=digest(notebook), code=sha256(json.dumps(code).encode()).hexdigest(),
                modules=modules, helpers=helpers, loaded=loaded, inputs=readers["INPUTS"], sdk=readers["SDK"],
                judge=digest(Path(__file__)), audit=AUDIT, conflicts=CONFLICTS, fresh=digest(fresh),
                cases=cases, totals=totals, **readers["latency"](timings))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("benchmarks", "kit", "notebook", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--fresh", required=True, type=Path)
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run Python -I -B with assertions enabled")
    paths = [path.resolve() for path in (args.benchmarks, args.kit, args.notebook, args.fresh)]
    with TemporaryDirectory() as folder, chdir(folder):
        report = audit(*paths)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)
    print(report["totals"], report["p95_ms"])
