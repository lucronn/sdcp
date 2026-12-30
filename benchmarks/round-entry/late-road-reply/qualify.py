"""Check two patch builds, the ordinary installed builder, and the retained road and notebook tests."""
from argparse import ArgumentParser
from difflib import unified_diff
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
from shutil import copyfile, copytree, ignore_patterns
from subprocess import run
import sys
from time import monotonic
import unittest


HERE = Path(__file__).resolve().parent
PARENT = "c81683654d1c15579ee4da5d97fe278567c49f8eb1f013a2d2bc00ad79938546"
MANIFEST = "86bed35fef13135422abbdd73b7bf8fe856baf64cb916835139eb490a11b0a71"
INSTALLED_TESTS = "d73dd9da7ad69813279053b227e3baa0019df2ccb099fee6ad538d7fe363102c"
ROAD_SUITES = {"road-crossing": ("traffic", "routes"), "unseen-roads": ("roles", "strips"),
              "curb-detection": ("directions", "marker", "grammar"), "road-edges": ("edge", "route")}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x") as handle:
        print(json.dumps(data, indent=2, allow_nan=False), file=handle)


def clock_fixture(source, output):
    """Keep the original road/landing sequence and represent the delivery and release on separate packets."""
    assert digest(source) == "80eda0310530e37071d62ef00cab4062338b6583f3e8f66602fbcd40c1c27c79"
    original = source.read_text()
    start = original.index("        for i, row in enumerate((0, 1, 2, 0, 1, 2, 3, 4), 1):")
    end = original.index("\n    def test_no_marker_after_step", start)
    changed = original[:start] + '''        # The delivery packet pictures the old row. The key has just gone down.
        released = camera()
        for row, landed in zip((0, 1, 2, 0, 1, 2, 3, 4), (1, 2, 0, 1, 2, 3, 4, 5)):
            self.assertEqual(decision(player, released), ("press_key", "ArrowUp"))
            frame = released.frame + 4
            delivery = camera(frame, row=row)
            delivery.info["watchdog_frames"] = 200
            delivery.held = dict(keys=["ArrowUp"], buttons=[], pointer=None)
            delivery.program_left_s = .05
            release = dict(start_frame=frame + 1, end_frame=frame + 201, keys=[], buttons=[], x=None, y=None)
            delivery.program = [dict(release, keys=["ArrowUp"], start_frame=frame, end_frame=frame + 1), release]
            self.assertEqual(decision(player, delivery), ("skip", None))
            released = camera(frame + 4, row=landed)
            released.info["watchdog_frames"] = 200
            released.last_action["tool"] = "skip"
            released.held = dict(keys=[], buttons=[], pointer=None)
            released.program = [release]
        self.assertEqual(decision(player, released), ("skip", None))
        final = camera(released.frame + 4, row=5)
        final.info["watchdog_frames"] = 200
        final.held, final.program = released.held, released.program
        final.last_action["tool"] = "skip"
        self.assertEqual(decision(player, final), ("skip", None))
''' + original[end:]
    target = output / "test_traffic_clock.py"
    target.write_text(changed)
    patch = unified_diff(original.splitlines(True), changed.splitlines(True), "a/test_traffic.py", "b/test_traffic.py")
    (output / "traffic-clock.patch").write_text("".join(patch))
    return target


def installed_tests(args):
    root = args.install
    sys.path[:0] = [str(root), str(args.kit)]
    os.chdir(root)
    import agent
    import moving_lanes

    assert Path(agent.__file__) == root / "agent.py" and Path(moving_lanes.__file__) == root / "moving_lanes.py"
    sources = {p.relative_to(root / "tests").as_posix(): digest(p) for p in (root / "tests").rglob("*.py")}
    checksum = sha256(json.dumps(sources, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert checksum == INSTALLED_TESTS
    suite = unittest.defaultTestLoader.discover("tests")
    count = suite.countTestCases()
    result = unittest.TextTestRunner().run(suite)
    ok = (result.wasSuccessful() and count == result.testsRun == 1112 and not result.skipped
          and not result.expectedFailures and not result.unexpectedSuccesses)
    save(args.output, dict(passed=ok, tests=result.testsRun, discovered=count, errors=len(result.errors),
                           failures=len(result.failures), skipped=len(result.skipped),
                           expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses),
                           suite=checksum, modules={p: digest(root / p) for p in ("agent.py", "moving_lanes.py")}))
    if not ok:
        raise SystemExit(1)


def qualify(args):
    prior = args.benchmarks / "round-entry/restart-phrases/build.json"
    assert digest(prior) == MANIFEST and digest(args.parent) == PARENT
    assert not args.current.samefile(args.copy), "Provide two independent patch builds"
    before = read(prior)["files"]
    current = read(args.current / "build.json")
    assert current["previous"] == PARENT and len(before) == 34 and before.keys() == current["files"].keys()
    assert {k for k, v in before.items() if v != current["files"][k]} == {"moving_lanes.py"}
    assert current["patches"] == read(prior)["patches"] | {"road.patch": digest(HERE / "road.patch")}
    for build in (args.current, args.copy):
        for filename in ("sdcp-contest.ipynb", "build.json", "imports.json"):
            assert (args.current / filename).read_bytes() == (build / filename).read_bytes()
        assert digest(build / "sdcp-contest.ipynb") == current["notebook"] and not read(build / "imports.json")["errors"]
        assert {p.name: digest(p) for p in (build / "modules").glob("*.py")} == current["files"]
    assert all(digest(args.install / name) == pin for name, pin in before.items())
    args.output.mkdir(parents=True)
    installed = args.output / "installed"
    copytree(args.install, installed, ignore=ignore_patterns("__pycache__", "*.pyc"))
    for name, pin in current["files"].items():
        copyfile(args.current / "modules" / name, installed / name)
        assert digest(installed / name) == pin

    commands = args.output / "commands.jsonl"
    env = dict(os.environ, VECLIB_MAXIMUM_THREADS="1", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")

    def execute(name, script, arguments, *, isolate=True, historical_traffic=False):
        command = [sys.executable, *(["-I"] if isolate else []), "-B", str(script), *map(str, arguments)]
        path = args.output / (name + ".log")
        start = monotonic()
        with path.open("xb") as output:
            result = run(command, cwd=installed, env=env, stdout=output, stderr=output)
        # The command paths in the public receipt use the same argument names as the CLI.
        roots = {installed: "$STAGED", args.output: "$OUTPUT", args.benchmarks: "$BENCHMARKS", args.kit: "$KIT",
                 args.current: "$CURRENT", args.archive: "$ARCHIVE", args.source: "$SOURCE", args.parent: "$PARENT",
                 args.install: "$INSTALL", HERE.parent: "$ROUND"}
        tokens = ["python"]
        for arg in command[1:]:
            resolved = Path(arg)
            base = next((p for p in roots if resolved.is_relative_to(p)), None)
            tokens.append(str(Path(roots[base]) / resolved.relative_to(base)) if base else arg)
        with commands.open("a") as ledger:
            print(json.dumps(dict(check=name, command=tokens, script=digest(script), exit=result.returncode,
                                  seconds=round(monotonic() - start, 3), log_sha256=digest(path))), file=ledger)
        print(name, "exit", result.returncode, flush=True)
        if historical_traffic:
            log = path.read_text()
            assert result.returncode == 1 and log.count(" ... ok\n") == 11 and log.count(" ... FAIL\n") == 1
            assert "test_arrival_and_reset (__main__.Traffic.test_arrival_and_reset) ... FAIL" in log
            assert "Ran 12 tests in " in log and log.rstrip().endswith("FAILED (failures=1)")
        else:
            result.check_returncode()

    normal = args.output / "normal.ipynb"
    execute("normal", installed / "build_submission.py", [normal], isolate=False)
    assert digest(normal) == current["notebook"]
    execute("restore", HERE.parent / "one-key/restore.py",
            [args.benchmarks, args.source, args.current, args.parent, "--module", "moving_lanes.py"])
    restored = read(args.output / "restore.log")
    assert restored == dict(notebook=current["notebook"], clean=34, overwritten=34, packed=22)
    save(args.output / "restore.json", restored)
    execute("installed", Path(__file__).resolve(), ["installed", installed, args.kit, args.output / "tests.json"])
    fixtures = {}
    for group, names in (("fresh", ("volley-trial", "volley-proof", "strike-trial", "strike-proof")),
                         ("known", ("rally-trial", "aim-trial"))):
        for name in names:
            location = f"{group}/pairs/{name}"
            folder = args.archive / location
            pins = {f: digest(folder / f) for f in ("pictures.json", "camera-requests.jsonl", "turns.jsonl")}
            keys = {key for row in read(folder / "pictures.json") for _, key in row["recent"]}
            assert all(digest(folder / "pictures" / (key + ".jpg")) == key for key in keys)
            fixtures[location] = dict(manifests=pins, verified_jpegs=len(keys))
    save(args.output / "fixtures.json", fixtures)
    assert digest(args.output / "fixtures.json") == "8d0e035847cb46c028698099352d450ee3030645506575493745a253588e173e"
    execute("regressions", args.benchmarks / "target-roles/regressions.py",
            [args.benchmarks, args.current / "modules", args.kit, args.archive, args.output / "regressions.json"])
    regression = read(args.output / "regressions.json")
    assert regression["passed"] and regression["tests"] == 230 and not regression["changed"]
    roads = {}
    for directory, tests in ROAD_SUITES.items():
        for name in tests:
            path = args.output / (name + "-tests.json")
            script = args.benchmarks / directory / ("test_" + name + ".py")
            if name == "traffic":
                execute("original-traffic", script, [args.current / "modules", args.kit, path], historical_traffic=True)
                script = clock_fixture(script, args.output)
                execute("corrected-parent-traffic", script, [args.install, args.kit, args.output / "parent-traffic.json"])
                assert read(args.output / "parent-traffic.json")["tests"] == 12
            execute(name, script, [args.current / "modules", args.kit, path])
            receipt = read(path)
            assert receipt["passed"] and receipt["tests"] == read(args.benchmarks / "road-edges" / path.name)["tests"]
            assert all(current["files"][k] == v for k, v in receipt["modules"].items())
            roads[name] = receipt["tests"]
    assert sum(roads.values()) == 77 and all(digest(installed / k) == v for k, v in current["files"].items())
    save(args.output / "qualification.json", dict(parent=PARENT, notebook=current["notebook"],
         normal_rebuild=digest(normal), patch_builds=2, changed=["moving_lanes.py"], modules=34,
         clean=34, overwritten=34, packed=22, installed=read(args.output / "tests.json")["tests"],
         regressions=regression["tests"], original_road=dict(passed=76, failed=1, total=77,
         failed_case="Traffic.test_arrival_and_reset", source=digest(args.benchmarks / "road-crossing/test_traffic.py")),
         corrected_fixture=dict(patch=digest(args.output / "traffic-clock.patch"), parent_passed=12, candidate_passed=12),
         road_suites_with_corrected_fixture=roads, corrected_road_total=sum(roads.values()),
         python=sys.version.split()[0], packages={n: version(n) for n in ("Pillow", "numpy", "polars")},
         tools={"qualify.py": digest(Path(__file__)), "build.py": digest(HERE.parent / "tap-response/build.py"),
                "commands.jsonl": digest(commands), "build_submission.py": digest(installed / "build_submission.py")},
         checks={p.name: digest(p) for p in sorted(args.output.glob("*.json"))}))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    tasks = cli.add_subparsers(dest="task", required=True)
    for name, fields in (("check", "parent current copy benchmarks source kit install archive output"),
                         ("installed", "install kit output")):
        cmd = tasks.add_parser(name)
        for field in fields.split():
            cmd.add_argument(field, type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    opts = cli.parse_args()
    (qualify if opts.task == "check" else installed_tests)(opts)
