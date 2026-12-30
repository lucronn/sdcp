"""Rebuild the patrol candidate, check its ordinary installation, and replay the retained game tests."""
from argparse import ArgumentParser
import ast
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
from runpy import run_path
from shutil import copyfile, copytree, ignore_patterns
from subprocess import run
import sys
from time import monotonic


HERE = Path(__file__).resolve().parent
PARENT = "647872bca94519bf361c98f37bf10a1879757ba7d7d35d6a46a54eb6cbbe0e8f"
MANIFEST = "df5314c5bbad8863dca3415a60e177cb0d8cc9e3129ea7948c9981dcaacbcba9"
R35_ROUND = "7b40e635253bfef26a09890b977f3b417e685e0698a8fc99b879ff4b7f971896"
R35_HOLDOUT = "a992e452c9807428cbee67ad1fcf2ec13b58bbb006d61fc1640e8579c3a636ab"
RECOVERED = "424f376024073e4c4fe1ff4c9e3f829280d06e9772a6e806833f3a00c58c9ac7"
STOCK_ARCHIVE = "5b9636e84969f6818a814d53fb57b88ee4a005dd5615a07a4e3eb92cf1412b81"
STOCK_TURNS = "9d71c2ea9638b4314b57c22ad4fb9757516aaadb38df8dbeb24e0641e79faf3c"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def pinned(path, pin):
    assert digest(path) == pin, path
    return read(path)


def save(path, data):
    with path.open("x") as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)


def definition_changes(parent, candidate):
    """Name source-level changes to functions, classes and the ordinary player methods."""
    def definitions(root):
        return {n.name: n for n in root.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}

    def compare(before, after):
        return dict(added=sorted(after.keys() - before.keys()), removed=sorted(before.keys() - after.keys()),
                    changed=sorted(k for k in before.keys() & after.keys() if ast.dump(before[k]) != ast.dump(after[k])))

    before, after = (definitions(ast.parse(path.read_bytes())) for path in (parent, candidate))
    return dict(top_level=compare(before, after), agent_methods=compare(definitions(before["Agent"]), definitions(after["Agent"])))


def qualify(args):
    rounds = args.benchmarks / "round-entry"
    road = rounds / "late-road-reply"
    instructions = rounds / "round-instructions"
    assert digest(args.parent) == PARENT
    prior = pinned(instructions / "build.json", MANIFEST)
    assert digest(args.parent.parent / "build.json") == MANIFEST
    parent_modules = args.parent.parent / "modules"
    assert {p.name: digest(p) for p in parent_modules.glob("*.py")} == prior["files"]
    patch_pin = digest(args.patch)
    assert args.patch.name == "patrol.patch" and args.patch.name not in prior["patches"]
    historic = read(args.benchmarks / "flight-closing/stock-clock/downloads.json")["full-stock-flight.tar.zst"]
    assert (historic["bytes"], historic["sha256"]) == (97931937, STOCK_ARCHIVE)
    assert digest(args.game / "turns.jsonl") == STOCK_TURNS
    args.checks.mkdir(parents=True, exist_ok=False)
    args.build.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1")
    installed = args.checks / "installed"
    logs = args.checks / "commands.jsonl"

    def execute(label, script, params, *, cwd=None, stdout=None, isolated=True):
        command = [sys.executable, *(["-I"] if isolated else []), "-B", str(script), *map(str, params)]
        source_pin = digest(script)
        started = monotonic()
        log = args.checks / (label + ".log")
        with log.open("xb") as handle:
            result = run(command, cwd=cwd or args.checks, env=env, capture_output=False,
                         stdout=-1 if stdout else handle, stderr=handle)
        if stdout:
            (args.checks / stdout).write_bytes(result.stdout)
        roots = {HERE.parent: "$ROUND", args.checks: "$CHECKS", args.parent: "$PARENT", args.parent.parent: "$PARENT_BUILD", args.source: "$SOURCE",
                 args.kit: "$KIT", args.benchmarks: "$BENCH", args.build: "$BUILD", args.archive: "$ARCHIVE",
                 args.patch: "$PATCH", args.install: "$INSTALL", args.game: "$GAME"}
        tokens = ["python"]
        for arg in command[1:]:
            p = Path(arg)
            root = next((k for k in roots if p.is_relative_to(k)), None)
            tokens.append(str(Path(roots[root]) / p.relative_to(root)) if root else arg)
        with logs.open("a") as stream:
            print(json.dumps(dict(check=label, argv=tokens, script=source_pin, exit=result.returncode,
                                  seconds=round(monotonic() - started, 3), log=digest(log))), file=stream)
        print(label, "exit", result.returncode, flush=True)
        result.check_returncode()
        assert digest(script) == source_pin

    builder = HERE.parent / "tap-response/build.py"
    for folder in ("release", "copy"):
        execute("build-" + folder, builder, [args.parent, args.source, args.kit, args.benchmarks,
                args.build / folder, "--base", "round-instructions", "--patch", args.patch])
    release = args.build / "release"
    modules = release / "modules"
    for name in ("sdcp-contest.ipynb", "build.json", "imports.json"):
        assert (release / name).read_bytes() == (args.build / "copy" / name).read_bytes()
    assert not read(release / "imports.json")["errors"]
    manifest = read(release / "build.json")
    notebook = release / "sdcp-contest.ipynb"
    assert digest(notebook) == manifest["notebook"] and manifest["previous"] == PARENT
    assert manifest["patches"] == prior["patches"] | {args.patch.name: patch_pin}
    files = manifest["files"]
    assert len(files) == 34 and files.keys() == prior["files"].keys()
    assert {n for n, pin in files.items() if pin != prior["files"][n]} == {"agent.py"}
    assert all(digest(modules / n) == digest(args.build / "copy/modules" / n) == pin for n, pin in files.items())
    print("Verified candidate", manifest["notebook"], flush=True)
    copytree(args.install, installed, ignore=ignore_patterns("__pycache__", "*.pyc"))
    for name in files:
        copyfile(modules / name, installed / name)
    assert digest(installed / "build_submission.py") == "b953d5ca8a5b9a1960d70deb6e3bfadc11a9913d868a059ea95d94ab63d29304"
    normal = args.checks / "normal.ipynb"
    execute("normal", installed / "build_submission.py", [normal], cwd=installed, isolated=False)
    assert digest(normal) == manifest["notebook"]
    execute("restore", rounds / "one-key/restore.py", [args.benchmarks, args.source, release, args.parent],
            stdout="restore.json")
    assert read(args.checks / "restore.json") == dict(notebook=manifest["notebook"], clean=34, overwritten=34, packed=22)
    execute("installed", road / "qualify.py", ["installed", installed, args.kit, args.checks / "tests.json"])
    execute("regressions", args.benchmarks / "target-roles/regressions.py",
            [args.benchmarks, modules, args.kit, args.archive, args.checks / "regressions.json"])
    execute("restart", rounds / "restart-phrases/test_restart.py", [modules, args.kit, args.benchmarks], stdout="restart.json")
    execute("road", road / "test_late.py", ["candidate", notebook, modules, args.kit,
            args.benchmarks / "road-crossing/rematch/cameras/cross.tar.xz", args.checks / "road.json"])
    road_check = read(args.checks / "road.json")
    recovered = pinned(road / "recovered.json", RECOVERED)
    assert road_check == recovered | {"modules": files, "notebook": manifest["notebook"]}
    road_behavior = {k: v for k, v in road_check.items() if k not in ("modules", "notebook")}
    road_fingerprint = sha256(json.dumps(road_behavior, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert road_fingerprint == "55d0a9dc0d3c71f7200e04261c0d4164f62c067c1844944feb6e9b27a29e4e4d"
    previous = run_path(str(road / "qualify.py"))
    road_counts = {}
    for folder, names in previous["ROAD_SUITES"].items():
        for name in names:
            script = args.benchmarks / folder / ("test_" + name + ".py")
            if name == "traffic":
                script = previous["clock_fixture"](script, args.checks)
                assert digest(args.checks / "traffic-clock.patch") == digest(road / "tests/traffic-clock.patch")
            output = args.checks / (name + "-tests.json")
            execute(name, script, [modules, args.kit, output])
            receipt = read(output)
            assert receipt["passed"] and receipt["tests"] == read(road / "tests" / output.name)["tests"]
            assert all(files[n] == pin for n, pin in receipt["modules"].items())
            road_counts[name] = receipt["tests"]
    assert sum(road_counts.values()) == 77
    original_round = pinned(instructions / "checks/instructions-candidate.json", R35_ROUND)
    for role, build, pin, agent in (("parent", args.parent.parent, PARENT, prior["files"]["agent.py"]),
                                    ("candidate", release, manifest["notebook"], files["agent.py"])):
        output = args.checks / ("instructions-" + role + ".json")
        # This checker's "candidate" denotes any revision after its R34 control.
        execute("instructions-" + role, instructions / "test_round.py",
                ["candidate", build, args.kit, args.benchmarks, output])
        assert read(output) == original_round | {"notebook": pin, "agent": agent}
    assert original_round["matching"] == original_round["cases"] == 144
    assert original_round["eligible"] == 22 and original_round["false_accepts"] == 0
    heldout = args.checks / "holdout.json"
    execute("holdout", instructions / "language.py", [args.benchmarks, args.kit, release,
            instructions / "deck.json", heldout, manifest["notebook"]])
    previous_holdout = pinned(instructions / "holdout-candidate.json", R35_HOLDOUT)
    assert read(heldout) == previous_holdout | {"player": manifest["notebook"], "agent": files["agent.py"]}
    patrol_report = args.checks / "patrol.json"
    execute("patrol", HERE / "test_patrol.py", [args.parent.parent, release, args.kit, args.game, patrol_report])
    patrol = read(patrol_report)
    assert patrol["passed"] is True and patrol["tests"] > 0
    totals = {}
    for filename, count in (("tests", 1112), ("regressions", 230), ("restart", 13)):
        report = read(args.checks / (filename + ".json"))
        assert report["passed"] and report["tests"] == count
        totals[filename] = count
    assert all(digest(installed / name) == pin for name, pin in files.items())
    assert digest(args.patch) == patch_pin
    save(args.checks / "qualification.json", dict(notebook=manifest["notebook"], parent=PARENT,
         size=notebook.stat().st_size, agent=files["agent.py"], changed=["agent.py"], patch=patch_pin,
         parent_bytes=args.parent.stat().st_size, agent_bytes=(modules / "agent.py").stat().st_size,
         parent_agent_bytes=(parent_modules / "agent.py").stat().st_size,
         definitions=definition_changes(parent_modules / "agent.py", modules / "agent.py"),
         clean=34, overwritten=34, packed=22, normal_rebuild=digest(normal), patch_builds=2,
         checks=totals, road_matches_previous=True, road_reference=RECOVERED, road_behavior=road_fingerprint,
         retained_road_tests=road_counts,
         round_matching=original_round["matching"], round_eligible=original_round["eligible"],
         round_false_accepts=original_round["false_accepts"], holdout=previous_holdout["totals"],
         patrol_tests=patrol["tests"], historical_archive=STOCK_ARCHIVE, historical_ledger=STOCK_TURNS,
         commands=digest(logs), qualifier=digest(Path(__file__)),
         python=platform.python_version(), platform=platform.system(), architecture=platform.machine(),
         packages={n: version(n) for n in ("IPython", "numpy", "Pillow", "polars", "pyarrow")},
         reports={p.name: digest(p) for p in sorted(args.checks.glob("*.json"))}))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("parent", "source", "kit", "benchmarks", "install", "archive", "patch", "build", "checks", "game"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    qualify(parser.parse_args())
