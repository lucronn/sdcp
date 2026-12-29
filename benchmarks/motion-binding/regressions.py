"""Run the prior suites and the additional paddle and instruction tests."""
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
    parent = benchmarks / "motion-controls"
    expected = json.loads((parent / "regressions.json").read_bytes())["sha256"]
    runner = parent / "regressions.py"
    assert digest(runner) == "d4f148b6721c72285054762308093cff2676346fba55aa846bf8699120385771"
    assert digest(parent / "regressions.json") == "75f8d4c19dd86c2023c68af77bfda5abf051bece2ca24fc46b9b4ebaee258610"
    regression = run_path(str(runner))
    with TemporaryDirectory() as temp:
        result = Path(temp) / "prior.json"
        regression["check"](benchmarks, modules, kit, archive, result)
        report = json.loads(result.read_bytes())
    for name, pin in expected.items():
        if not name.startswith("modules/"):
            assert report["sha256"][name] == pin, name
    execute = run_path(str(benchmarks / "visible-controls/regressions.py"))["execute"]
    tests = ("test_guard.py", "test_intent.py")
    for name in tests:
        path = HERE / name
        report["sha256"][name] = digest(path)
        report["suites"][name] = execute(name, [path, modules, kit])
    files = {**{name: HERE / name for name in tests},
             **{"modules/" + file.name: file for file in modules.glob("*.py")}}
    report["changed"].extend(name for name, path in files.items() if digest(path) != report["sha256"][name])
    report["tests"] = sum(suite["tests"] for suite in report["suites"].values())
    report["passed"] = not report["changed"] and all(suite["passed"] for suite in report["suites"].values())
    with output.open("x") as f:
        print(json.dumps(report, indent=2), file=f)
    print(len(report["suites"]), "suites,", report["tests"], "tests", "passed" if report["passed"] else "FAILED")
    return report["passed"]


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "modules", "kit", "archive", "output"):
        cli.add_argument(key, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated:
        cli.error("Use python -I -B with assertions enabled")
    if not check(**vars(args)):
        raise SystemExit(1)
