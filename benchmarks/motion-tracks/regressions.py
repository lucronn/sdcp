"""Run the 198 previous tests plus both motion tracking suites."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(benchmarks, modules, kit, archive, output):
    parent = benchmarks / "motion-evidence"
    runner = parent / "regressions.py"
    assert digest(runner) == "ed7479adffa746469c441f3084606afed19c0dea2775106c092aa8256536c82f"
    assert digest(parent / "regressions.json") == "585b201143ba380e1eb0d0eb21b5dc0c8cffa4953d1228f44fe4a65e56f2c81e"
    prior = json.loads((parent / "regressions.json").read_bytes())
    regression = run_path(str(runner))
    with TemporaryDirectory() as temp:
        result = Path(temp) / "prior.json"
        regression["check"](benchmarks, modules, kit, archive, result)
        report = json.loads(result.read_bytes())
    counts = {name: case["tests"] for name, case in report["suites"].items()}
    expected = {name: case["tests"] for name, case in prior["suites"].items()}
    retained = report["passed"] and counts == expected and report["tests"] == 198
    for name, pin in prior["sha256"].items():
        if not name.startswith("modules/"):
            assert report["sha256"][name] == pin, name
    execute = run_path(str(benchmarks / "visible-controls/regressions.py"))["execute"]
    tests = ("test_tracks_paddle.py", "test_tracks_aim.py")
    for name in tests:
        assert name not in report["suites"]
        path = HERE / name
        report["sha256"][name] = digest(path)
        report["suites"][name] = execute(name, [path, modules, kit])
    files = {**{name: HERE / name for name in tests},
             **{"modules/" + file.name: file for file in modules.glob("*.py")}}
    report["changed"].extend(name for name, path in files.items() if digest(path) != report["sha256"][name])
    report["tests"] = sum(suite["tests"] for suite in report["suites"].values())
    report["passed"] = retained and not report["changed"] and all(
        suite["passed"] for suite in report["suites"].values()
    )
    with output.open("x") as f:
        print(json.dumps(report, indent=2), file=f)
    print(len(report["suites"]), "suites,", report["tests"], "tests", "passed" if report["passed"] else "FAILED")
    return report["passed"]


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "modules", "kit", "archive", "output"):
        cli.add_argument(key, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    if not check(**vars(args)):
        raise SystemExit(1)
