"""Qualify the one-module instruction change through both builders, installation and retained game tests."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
from shutil import copyfile, copytree, ignore_patterns
from subprocess import run
import sys
from time import monotonic


HERE = Path(__file__).resolve().parent
PARENT = "126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293"
MANIFEST = "982e12f7a3306f96e6514950555f5c32b8e7859877f24a3e7c7627160b77610a"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x") as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)


def qualify(args):
    rounds = args.benchmarks / "round-entry"
    road = rounds / "late-road-reply"
    assert digest(args.parent) == PARENT and digest(road / "build.json") == MANIFEST
    prior = read(road / "build.json")
    patch_pin = digest(args.patch)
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
                 args.patch: "$PATCH", args.install: "$INSTALL"}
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
                args.build / folder, "--base", "late-road-reply", "--patch", args.patch])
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
    execute("restore", HERE.parent / "one-key/restore.py", [args.benchmarks, args.source, release, args.parent],
            stdout="restore.json")
    assert read(args.checks / "restore.json") == dict(notebook=manifest["notebook"], clean=34, overwritten=34, packed=22)
    execute("installed", road / "qualify.py", ["installed", installed, args.kit, args.checks / "tests.json"])
    execute("regressions", args.benchmarks / "target-roles/regressions.py",
            [args.benchmarks, modules, args.kit, args.archive, args.checks / "regressions.json"])
    execute("restart", rounds / "restart-phrases/test_restart.py", [modules, args.kit, args.benchmarks], stdout="restart.json")
    execute("road", road / "test_late.py", ["candidate", notebook, modules, args.kit,
            args.benchmarks / "road-crossing/rematch/cameras/cross.tar.xz", args.checks / "road.json"])
    road_check = read(args.checks / "road.json")
    assert road_check == read(road / "recovered.json") | {"modules": files, "notebook": manifest["notebook"]}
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
    for role, build, pin in (("parent", args.parent.parent, PARENT), ("candidate", release, manifest["notebook"])):
        output = args.checks / ("instructions-" + role + ".json")
        execute("instructions-" + role, HERE / "test_round.py", [role, build, args.kit, args.benchmarks, output])
        assert read(output)["notebook"] == pin
    totals = {}
    for filename, count in (("tests", 1112), ("regressions", 230), ("restart", 13)):
        report = read(args.checks / (filename + ".json"))
        assert report["passed"] and report["tests"] == count
        totals[filename] = count
    assert all(digest(installed / name) == pin for name, pin in files.items())
    save(args.checks / "qualification.json", dict(notebook=manifest["notebook"], parent=PARENT,
         size=notebook.stat().st_size, agent=files["agent.py"], changed=["agent.py"], patch=patch_pin,
         clean=34, overwritten=34, normal_rebuild=digest(normal), patch_builds=2,
         checks=totals, road_matches_previous=True, retained_road_tests=road_counts, commands=digest(logs),
         reports={p.name: digest(p) for p in sorted(args.checks.glob("*.json"))}))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("parent", "source", "kit", "benchmarks", "install", "archive", "patch", "build", "checks"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    qualify(parser.parse_args())
