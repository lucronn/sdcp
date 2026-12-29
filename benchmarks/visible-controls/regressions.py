"""Run each published control suite against the supplied player in a fresh interpreter."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import PIPE, STDOUT, run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
CURRENT = ("test_paddle.py", "test_aim.py", "test_freight.py", "test_exchange.py")
PRIOR = (
    "unfamiliar-game-coverage/test_targeting.py",
    "directed-drags/test_drag.py",
    "pointer-openings/test_opening.py",
    "target-exclusions/test_exclusions.py",
    "clear-shots/test_selection.py",
    "hazard-colors/test_hazards.py",
    "unfamiliar-game-coverage/test_movement.py",
    "crate-pushing/walking-cost/test_crate_puzzle.py",
    "unfamiliar-paddle/test_uncertain.py",
    "unfamiliar-paddle/pointer/test_pointer.py",
    "unfamiliar-paddle/edge-latency/test_paddle_outline.py",
    "unfamiliar-paddle/two-paddle-rally/test_two_paddle_rally.py",
    "unfamiliar-paddle/two-paddle-rally/at-wall/test_paddle_stripes.py",
    "unfamiliar-paddle/two-paddle-rally/at-wall/control-motion/steady/test_paddle_motion.py",
    "worded-game-starts/paddle-walls/enclosed-paddle/test_paddle_rails.py",
    "worded-game-starts/paddle-walls/command-clock/test_paddle_command_clock.py",
)
SWAPS = "tile-swaps/test_swaps.py"
HELPERS = ("tile-swaps/opening.py", "hazard-colors/probe.py")

# Several historical modules have no main function. Select exactly one module
# so the hazard tests can import earlier picture builders without counting them twice.
DISCOVER = """
import sys, unittest
sys.path[:0] = sys.argv[2:]
unittest.main(module=None, argv=['unittest', '-v', sys.argv[1]])
"""


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def execute(name, args):
    child = run([sys.executable, "-I", "-B", *args], stdout=PIPE, stderr=STDOUT, text=True)
    summary = re.findall(r"^Ran (\d+) tests? in ", child.stdout, re.MULTILINE)
    count = int(summary[0]) if len(summary) == 1 else 0
    # unittest returns zero even when it prints "OK (skipped=...)".
    passed = child.returncode == 0 and count > 0 and child.stdout.rstrip().endswith("\nOK")
    result = dict(exit=child.returncode, tests=count, passed=passed)
    if not passed:
        # Retain the traceback and test output without disclosing local checkout paths.
        result["log"] = re.sub(r"""(?<=["'])/[^"'\n]*/""", "", child.stdout)
    print(name, count, "passed" if passed else "FAILED", flush=True)
    return result


def check(benchmarks, modules, kit, output):
    sources = {name: benchmarks / name for name in (*PRIOR, SWAPS, *HELPERS)}
    sources.update({name: HERE / name for name in (*CURRENT, "regressions.py")})
    sources.update({"modules/" + path.name: path for path in modules.glob("*.py")})
    sources.update({str(path.relative_to(kit)): path for path in (kit / "gga").rglob("*.py")})
    hashes = {name: digest(path) for name, path in sorted(sources.items())}
    results = {}
    dependencies = [benchmarks / folder for folder in
                    ("unfamiliar-game-coverage", "directed-drags", "pointer-openings")]
    for name in PRIOR:
        path = sources[name]
        results[name] = execute(name, ["-c", DISCOVER, path.stem, modules, kit, path.parent, *dependencies])
    # The original swaps CLI expects a build folder containing a modules subdirectory.
    with TemporaryDirectory(dir=output.parent) as build:
        (Path(build) / "modules").symlink_to(modules, target_is_directory=True)
        results[SWAPS] = execute(SWAPS, [sources[SWAPS], build, kit])
    for name in CURRENT:
        results[name] = execute(name, [sources[name], modules, kit])
    changed = [name for name, path in sources.items() if digest(path) != hashes[name]]
    total = sum(row["tests"] for row in results.values())
    passed = not changed and all(row["passed"] for row in results.values())
    report = dict(python=sys.version.split()[0], sha256=hashes, suites=results,
                  changed=changed, tests=total, passed=passed)
    with output.open("x") as stream:
        print(json.dumps(report, indent=2), file=stream)
    if changed:
        print("Files changed during tests", *changed)
    print(len(results), "suites,", total, "tests", "passed" if passed else "FAILED")
    return passed


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "modules", "kit", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not check(args.benchmarks.resolve(), args.modules.resolve(), args.kit.resolve(), args.output):
        raise SystemExit(1)
