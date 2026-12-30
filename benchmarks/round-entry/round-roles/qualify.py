"""Qualify a round-binding patch against revision 35 and both public language decks."""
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
PARENT = "647872bca94519bf361c98f37bf10a1879757ba7d7d35d6a46a54eb6cbbe0e8f"
MANIFEST = "df5314c5bbad8863dca3415a60e177cb0d8cc9e3129ea7948c9981dcaacbcba9"
COMMANDS = "1017dc05092975b534dd2ed3990ab8bd14c6e6e8d92006f9bdbf6d1d7f4490d7"
LANGUAGE = "93b01c50d8fb5412d2b64395a1eac1296ff18f2917e8a20011084e9e8e0fb595"
DECK = "dae69a9e7494ab1d257b8582ec87d9e34881522eeb0c8a2452ddc991c9bd6c96"
KNOWN = "30edd01a28aa8f1b6e75f5b441eae99735d603ded47a812aa4ff4f7f8d3a626a"
PREVIOUS = "a992e452c9807428cbee67ad1fcf2ec13b58bbb006d61fc1640e8579c3a636ab"
RECOVERED = "424f376024073e4c4fe1ff4c9e3f829280d06e9772a6e806833f3a00c58c9ac7"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x") as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)


def check_instructions(args, execute, role, build, manifest):
    rounds = args.benchmarks / "round-entry"
    prior = rounds / "round-instructions"
    notebook = manifest["notebook"]
    agent = manifest["files"]["agent.py"]
    output = args.checks / ("instructions-" + role + ".json")
    execute("instructions-" + role, HERE / "test_roles.py", [role, build, args.kit, args.benchmarks, output])
    report = read(output)
    assert report["notebook"] == notebook and report["agent"] == agent
    focus = report["focused"]
    results = dict(matrix=report["matching"], retained_positive=len(report["role_checks"]),
                   retained_adverse=len(report["adverse"]), focused_deck=report["focused_deck"],
                   focused_matching=sum(c["state"] == c["canonical"] for c in focus if c["eligible"]),
                   focused_positive=sum(c["eligible"] for c in focus),
                   focused_adverse=sum(not c["eligible"] for c in focus))
    # Both decks are development data for this revision. Replay the original evaluator verbatim.
    for name, deck, reference, size, minimum, pin in (
        ("known", rounds / "control-reader/cases.json", "known-language-candidate.json", 24, 22, KNOWN),
        ("previous", prior / "deck.json", "holdout-candidate.json", 16, 12, PREVIOUS),
    ):
        assert digest(prior / reference) == pin
        original = read(prior / reference)
        label = name + "-" + role
        output = args.checks / (label + ".json")
        params = [args.benchmarks, args.kit, build, deck, output, notebook]
        if name == "known":
            params.append("--previous")
        execute(label, prior / "language.py", params)
        measured = read(output)
        assert measured["player"] == notebook and measured["agent"] == agent
        assert measured["original_camera_request"] == report["camera_request"]
        for key in ("legends", "canonical", "input_deck"):
            assert measured[key] == original[key], key
        totals = measured["totals"]
        results[name] = totals
        print(label, totals, flush=True)
        assert len(measured["legends"]) == 3 and totals["valid"] == totals["adverse"] == size
        assert totals["adverse_timed_on_any_legend"] == totals["adverse_plan_on_any_legend"] == 0
        if role == "parent":
            assert digest(output) == pin
        else:
            assert totals["valid_matching_all_legends"] >= minimum, totals
    return results


def qualify(args):
    rounds = args.benchmarks / "round-entry"
    road = rounds / "late-road-reply"
    previous = rounds / "round-instructions"
    assert digest(args.parent) == PARENT
    assert digest(args.parent.parent / "build.json") == digest(previous / "build.json") == MANIFEST
    prior = read(previous / "build.json")
    assert digest(previous / "language.py") == LANGUAGE and digest(previous / "deck.json") == DECK
    history = previous / "checks/commands.jsonl"
    assert digest(history) == COMMANDS
    scripts = {c["check"]: c["script"] for c in map(json.loads, history.read_bytes().splitlines())}
    # The shared builder now accepts revision 35. Keep every retained suite pinned to its original source.
    builder = rounds / "tap-response/build.py"
    scripts["build-release"] = scripts["build-copy"] = digest(builder)
    for role in ("parent", "candidate"):
        scripts["instructions-" + role] = digest(HERE / "test_roles.py")
        scripts["previous-" + role] = scripts["known-" + role] = LANGUAGE
    patch_pin = digest(args.patch)
    assert args.patch.name == "round-roles.patch" and args.patch.name not in prior["patches"]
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
    for field in ("parent", "source", "kit", "benchmarks", "install", "archive", "patch", "build", "checks"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    qualify(parser.parse_args())
