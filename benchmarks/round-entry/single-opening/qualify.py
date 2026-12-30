"""Qualify a single-opening patch against revision 37 and three historical instruction decks."""
from argparse import ArgumentParser
from hashlib import sha256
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
BASE = run_path(str(HERE / "build.py"))
PARENT = BASE["PARENT"]
MANIFEST = BASE["MANIFEST"]
COMMANDS = "654d4f69e171dbb6c434ad3b3668ef713e8ef0ef072a576852147d3aa276c6e7"
MATRIX = "9cd8bc542d91ff6d42d81d554b1d37777b5dcd5722decd3158c35295d8ef5c3c"
TEST_ROLES = "dffc0b1a0365e4e542ce6117dbdbab554d46287459bf9d10b2f9582ed3f8fb9e"
KNOWN = "95427c1d297eb155d428dcaadbd9df264bb17e75daae116a6c67c7af9d6491da"
PREVIOUS = "d1e7d4313c7bbc9f74517f6bb80efcaf053de9d7d20ae8a71ccc3961ec72bb00"
ROLES = "e3c0de18c99875ca63c79207aa37ff80b20d78a4e4b846cfcf421c4b425b882d"
RECOVERED = "424f376024073e4c4fe1ff4c9e3f829280d06e9772a6e806833f3a00c58c9ac7"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x") as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)


def matrix(args):
    # The original verifier also fixes a no-plan reply on the [Tap] Press legend.
    # Replay its experiment verbatim, then compare every timing decision below.
    script = args.benchmarks / "round-entry/round-roles/test_roles.py"
    assert digest(script) == TEST_ROLES
    args.mode = "candidate"  # The original parent mode is exclusive to revision 35.
    save(args.output, run_path(str(script))["experiment"](args))


def compare_state(before, after, timing, action):
    assert before["plan"] == after["plan"] and before[timing] == after[timing], (before, after)
    if before["plan"] is not None or before[timing] is not None:
        assert before[action] == after[action], (before, after)


def compare_matrix(reference, report):
    for key in ("registration", "camera_request", "focused_deck", "cases", "matching"):
        assert report[key] == reference[key], key
    assert report["cases"] == report["matching"] == 144
    for group, fields in (("matrix", ("expected", "actual")), ("role_checks", ("canonical", "revised")),
                          ("adverse", ("state",)), ("focused", ("canonical", "state"))):
        for old, new in zip(reference[group], report[group], strict=True):
            for key, value in old.items():
                if key in fields:
                    compare_state(value, new[key], "mode", "reply")
                else:
                    assert new[key] == value, (group, key, new)


def compare_deck(reference, report):
    for key in ("legends", "canonical", "input_deck", "reference", "original_camera_request"):
        assert report[key] == reference[key], key
    for old, new in zip(reference["rows"], report["rows"], strict=True):
        for key in ("author", "index", "group", "line", "timing_enabled", "plan_recognized", "canonical"):
            assert new[key] == old[key], (key, new["line"])
        for before, after in zip(old["states"], new["states"], strict=True):
            compare_state(before, after, "timing", "action")


def check_instructions(args, execute, role, build, manifest):
    rounds = args.benchmarks / "round-entry"
    prior = rounds / "round-roles"
    instructions = rounds / "round-instructions"
    notebook = manifest["notebook"]
    agent = manifest["files"]["agent.py"]
    label = "instructions-" + role
    output = args.checks / (label + ".json")
    execute(label, Path(__file__), ["--matrix", build, args.kit, args.benchmarks, output])
    report = read(output)
    assert report["notebook"] == notebook and report["agent"] == agent
    reference = prior / "checks/instructions-candidate.json"
    assert digest(reference) == MATRIX
    if role == "parent":
        assert digest(output) == MATRIX
    compare_matrix(read(reference), report)
    focus = report["focused"]
    results = dict(matrix=report["matching"], retained_positive=len(report["role_checks"]),
                   retained_adverse=len(report["adverse"]), focused_deck=report["focused_deck"],
                   focused_matching=sum(c["state"] == c["canonical"] for c in focus if c["eligible"]),
                   focused_positive=sum(c["eligible"] for c in focus),
                   focused_adverse=sum(not c["eligible"] for c in focus))
    for name, deck, reference, size, pin in (
        ("known", rounds / "control-reader/cases.json", "checks/known-candidate.json", 24, KNOWN),
        ("previous", instructions / "deck.json", "checks/previous-candidate.json", 16, PREVIOUS),
        ("roles", prior / "deck.json", "holdout-candidate.json", 16, ROLES),
    ):
        assert digest(prior / reference) == pin
        original = read(prior / reference)
        label = name + "-" + role
        output = args.checks / (label + ".json")
        params = [args.benchmarks, args.kit, build, deck, output, notebook]
        if name == "known":
            params.append("--previous")
        execute(label, instructions / "language.py", params)
        measured = read(output)
        assert measured["player"] == notebook and measured["agent"] == agent
        assert measured["original_camera_request"] == report["camera_request"]
        compare_deck(original, measured)
        totals = measured["totals"]
        results[name] = totals
        print(label, totals, flush=True)
        assert len(measured["legends"]) == 3 and totals["valid"] == totals["adverse"] == size
        assert totals["adverse_timed_on_any_legend"] == totals["adverse_plan_on_any_legend"] == 0
        if role == "parent":
            assert digest(output) == pin
    return results


def qualify(args):
    rounds = args.benchmarks / "round-entry"
    road = rounds / "late-road-reply"
    previous = rounds / "round-roles"
    assert digest(args.parent) == PARENT
    assert digest(args.parent.parent / "build.json") == digest(previous / "build.json") == MANIFEST
    prior = read(previous / "build.json")
    history = previous / "checks/commands.jsonl"
    assert digest(history) == COMMANDS
    scripts = {c["check"]: c["script"] for c in map(json.loads, history.read_bytes().splitlines())}
    assert scripts["build-release"] == scripts["build-copy"] == BASE["BUILDER"]
    assert scripts["instructions-parent"] == scripts["instructions-candidate"] == TEST_ROLES
    builder = HERE / "build.py"
    scripts["build-release"] = scripts["build-copy"] = digest(builder)
    for role in ("parent", "candidate"):
        scripts["instructions-" + role] = digest(Path(__file__))
        scripts["roles-" + role] = scripts["previous-" + role]
    patch_pin = digest(args.patch)
    assert args.patch.name == "single-opening.patch" and args.patch.name not in prior["patches"]
    args.checks.mkdir(parents=True, exist_ok=False)
    args.build.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1")
    installed = args.checks / "installed"
    logs = args.checks / "commands.jsonl"

    def execute(label, script, params, *, cwd=None, stdout=None, isolated=True):
        command = [sys.executable, *(["-I"] if isolated else []), "-B", str(script), *map(str, params)]
        source_pin = digest(script)
        assert source_pin == scripts[label], script
        started = monotonic()
        log = args.checks / (label + ".log")
        with log.open("xb") as handle:
            result = run(command, cwd=cwd or args.checks, env=env, capture_output=False,
                         stdout=-1 if stdout else handle, stderr=handle)
        if stdout:
            (args.checks / stdout).write_bytes(result.stdout)
        roots = {args.patch: "$PATCH", args.checks: "$CHECKS", args.parent: "$PARENT",
                 args.parent.parent: "$PARENT_BUILD", args.source: "$SOURCE", args.kit: "$KIT",
                 HERE: "$HERE", args.benchmarks: "$BENCH", args.build: "$BUILD",
                 args.archive: "$ARCHIVE", args.install: "$INSTALL"}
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

    for folder in ("release", "copy"):
        execute("build-" + folder, builder, [args.parent, args.source, args.kit, args.benchmarks,
                args.build / folder, "--base", "round-roles", "--patch", args.patch])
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
    assert digest(road / "recovered.json") == RECOVERED
    assert road_check == read(road / "recovered.json") | {"modules": files, "notebook": manifest["notebook"]}
    suites = run_path(str(road / "qualify.py"))
    road_counts = {}
    for folder, names in suites["ROAD_SUITES"].items():
        for name in names:
            script = args.benchmarks / folder / ("test_" + name + ".py")
            if name == "traffic":
                script = suites["clock_fixture"](script, args.checks)
                assert digest(args.checks / "traffic-clock.patch") == digest(road / "tests/traffic-clock.patch")
            output = args.checks / (name + "-tests.json")
            execute(name, script, [modules, args.kit, output])
            receipt = read(output)
            assert receipt["passed"] and receipt["tests"] == read(road / "tests" / output.name)["tests"]
            assert all(files[n] == pin for n, pin in receipt["modules"].items())
            road_counts[name] = receipt["tests"]
    assert sum(road_counts.values()) == 77
    totals = {}
    for filename, count in (("tests", 1112), ("regressions", 230), ("restart", 13)):
        report = read(args.checks / (filename + ".json"))
        assert report["passed"] and report["tests"] == count
        totals[filename] = count
    language = dict(parent=check_instructions(args, execute, "parent", args.parent.parent, prior),
                    candidate=check_instructions(args, execute, "candidate", release, manifest))
    assert all(digest(installed / name) == pin for name, pin in files.items())
    assert digest(args.patch) == patch_pin and digest(notebook) == manifest["notebook"]
    save(args.checks / "qualification.json", dict(notebook=manifest["notebook"], parent=PARENT,
         size=notebook.stat().st_size, agent=files["agent.py"], changed=["agent.py"], patch=patch_pin,
         clean=34, overwritten=34, packed=22, normal_rebuild=digest(normal), patch_builds=2,
         checks=totals, road_matches_previous=True, retained_road_tests=road_counts, commands=digest(logs),
         language=language, qualifier=digest(Path(__file__)), python=platform.python_version(),
         platform=platform.system(), architecture=platform.machine(),
         reports={p.name: digest(p) for p in sorted(args.checks.glob("*.json"))}))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    if sys.argv[1:2] == ["--matrix"]:
        for field in ("build", "kit", "benchmarks", "output"):
            parser.add_argument(field, type=lambda p: Path(p).resolve())
        matrix(parser.parse_args(sys.argv[2:]))
        sys.exit(0)
    for field in ("parent", "source", "kit", "benchmarks", "install", "archive", "patch", "build", "checks"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    qualify(parser.parse_args())
