"""Run the 222 previous tests plus the cross-field click suite."""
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
    parent = benchmarks / "motion-tracks"
    runner = parent / "regressions.py"
    assert digest(runner) == "e5e2ad7972a449c7c7380a47e8dd75a921e2f6fc2a7d734bd4b3aae339f2ed0a"
    assert digest(parent / "regressions.json") == "3b0460b47000f73303030d591a3544f6c7b3ad0c2c570bb5992bb90195fdc2db"
    prior = json.loads((parent / "regressions.json").read_bytes())
    regression = run_path(str(runner))
    with TemporaryDirectory() as temp:
        result = Path(temp) / "prior.json"
        regression["check"](benchmarks, modules, kit, archive, result)
        report = json.loads(result.read_bytes())
    counts = {name: case["tests"] for name, case in report["suites"].items()}
    expected = {name: case["tests"] for name, case in prior["suites"].items()}
    retained = report["passed"] and counts == expected and report["tests"] == 222
    for name, pin in prior["sha256"].items():
        if not name.startswith("modules/"):
            assert report["sha256"][name] == pin, name
    execute = run_path(str(benchmarks / "visible-controls/regressions.py"))["execute"]
    path = HERE / "test_roles_click.py"
    assert path.name not in report["suites"]
    report["sha256"][path.name] = digest(path)
    report["suites"][path.name] = execute(path.name, [path, modules, kit])
    files = {"modules/" + file.name: file for file in modules.glob("*.py")}
    files[path.name] = path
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
