"""Qualify the round instruction change against the installed revision 50."""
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
PREVIOUS_CHECKS = "3d2b48f154bade6318d2398058ca71183e3286d45d52405a268ab710c81865d8"
PREVIOUS_WORDS = "1d37273c6e29ff352b96f56b6ea4b37d6605a95f581be5497240e3cc8bb145ef"
WORDS = "12d9843108f5892fc345933ae36e4d132bc38a07d73fa30c0c84cae19c3b2d50"
RECOVERED = "424f376024073e4c4fe1ff4c9e3f829280d06e9772a6e806833f3a00c58c9ac7"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x") as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)


def compare_retries(expected, measured):
    """A changed line must recover the complete reference reply on all three legends."""
    canonical = expected["canonical"]
    assert len(canonical) == 3
    recovered = 0
    for old, new in zip(expected["rows"], measured["rows"], strict=True):
        if old == new:
            continue
        assert old["group"] == "eligible" and not all(old["canonical"]), old["line"]
        assert new == old | dict(states=canonical, canonical=[True] * 3, timing_enabled=[True] * 3,
                                 plan_recognized=[True] * 3), old["line"]
        recovered += 1
    totals = expected["totals"].copy()
    totals["valid_matching_all_legends"] += recovered
    assert measured == expected | dict(rows=measured["rows"], totals=totals)
    assert totals["adverse_timed_on_any_legend"] == totals["adverse_plan_on_any_legend"] == 0


def check_words(args, execute, role, build, notebook, totals):
    """Require both forms of each retained instruction, counting each heading once."""
    rounds = args.benchmarks / "round-entry"
    source = rounds / "monochrome/words.json"
    assert digest(source) == PREVIOUS_WORDS
    original = read(source)
    assert original["notebook"] == PARENT
    label = "words-" + role
    output = args.checks / (label + ".json")
    execute(label, rounds / "named-controls/language.py", [args.benchmarks, args.kit, build, notebook],
            stdout=output.name)
    if role == "parent":
        assert digest(output) == PREVIOUS_WORDS
    report = read(output)
    assert report["notebook"] == notebook
    for key in ("camera", "forms", "expected", "focused"):
        assert report[key] == original[key], key
    assert report["decks"].keys() == original["decks"].keys()
    both = dict(retry=0, first=0)
    gains = {}
    for name, prior in original["decks"].items():
        deck = report["decks"][name]
        assert deck["source"] == prior["source"] and deck["policy"] == prior["policy"]
        gained = {}
        for form in ("labelled", "written"):
            before = set(prior[form]["supported"])
            after = set(deck[form]["supported"])
            assert before <= after and not deck[form]["false_activations"], (name, form)
            gained[form] = sorted(after - before)
        matched = set(deck["labelled"]["supported"]) & set(deck["written"]["supported"])
        retained = set(prior["labelled"]["supported"]) & set(prior["written"]["supported"])
        both[deck["policy"]] += len(matched)
        gains[name] = dict(**gained, both_forms=sorted(matched - retained))
    totals["words"] = report["totals"]
    totals["both_forms"] = both
    print(label, both, flush=True)
    if role == "parent":
        assert both == dict(retry=42, first=10)
    else:
        totals["gains"] = gains
        assert both["retry"] >= 50 and both["first"] >= 14, both


def check_instructions(args, execute, role, build, manifest, reference):
    """Reproduce revision 50 exactly and retain its matrix, focused cases and adverse decisions."""
    rounds = args.benchmarks / "round-entry"
    previous = rounds / "monochrome"
    instructions = rounds / "round-instructions"
    notebook = manifest["notebook"]
    player = manifest["files"]["agent.py"]
    totals = {}
    for name, deck in (
        ("instructions", None),
        ("known", rounds / "control-reader/cases.json"),
        ("previous", instructions / "deck.json"),
        ("roles", rounds / "round-roles/deck.json"),
    ):
        label = name + "-" + role
        output = args.checks / (label + ".json")
        source = previous / "checks" / (name + "-candidate.json")
        assert digest(source) == reference["reports"][source.name]
        expected = read(source)
        assert expected["agent"] == reference["agent"]
        expected["agent"] = player
        if deck is None:
            execute(label, rounds / "single-opening/qualify.py", ["--matrix", build, args.kit, args.benchmarks, output])
            assert expected["notebook"] == PARENT and expected["matching"] == expected["cases"] == 144
            expected["notebook"] = notebook
            assert read(output) == expected, label
            totals["matrix"] = expected["matching"]
        else:
            params = [args.benchmarks, args.kit, build, deck, output, notebook]
            if name == "known":
                params.append("--previous")
            execute(label, instructions / "language.py", params)
            assert expected["player"] == PARENT and expected["input_deck"] == digest(deck)
            expected["player"] = notebook
            measured = read(output)
            compare_retries(expected, measured)
            totals[name] = measured["totals"]
        if role == "parent":
            assert digest(output) == digest(source), label
    check_words(args, execute, role, build, notebook, totals)
    return totals


def qualify(args):
    rounds = args.benchmarks / "round-entry"
    road = rounds / "late-road-reply"
    previous = rounds / "monochrome"
    assert digest(args.parent) == PARENT
    assert digest(args.parent.parent / "build.json") == digest(previous / "build.json") == MANIFEST
    prior = read(previous / "build.json")
    assert digest(previous / "checks/qualification.json") == PREVIOUS_CHECKS
    reference = read(previous / "checks/qualification.json")
    assert reference["notebook"] == prior["notebook"] == PARENT
    assert reference["agent"] == prior["files"]["agent.py"]
    history = previous / "checks/commands.jsonl"
    assert digest(history) == reference["commands"]
    scripts = {c["check"]: c["script"] for c in map(json.loads, history.read_bytes().splitlines())}
    assert scripts["build-release"] == scripts["build-copy"] == digest(previous / "build.py")
    assert scripts["instructions-parent"] == scripts["instructions-candidate"] == digest(rounds / "single-opening/qualify.py")
    builder = HERE / "build.py"
    scripts["build-release"] = scripts["build-copy"] = digest(builder)
    scripts["words-parent"] = scripts["words-candidate"] = WORDS
    patch_pin = digest(args.patch)
    assert args.patch.name == "round-clauses.patch" and args.patch.name not in prior["patches"]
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
                args.build / folder, "--base", "monochrome", "--patch", args.patch])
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
    language = dict(parent=check_instructions(args, execute, "parent", args.parent.parent, prior, reference),
                    candidate=check_instructions(args, execute, "candidate", release, manifest, reference))
    assert len(logs.read_bytes().splitlines()) == len(scripts) == 27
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
    for field in ("parent", "source", "kit", "benchmarks", "install", "archive", "patch", "build", "checks"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    qualify(parser.parse_args())
