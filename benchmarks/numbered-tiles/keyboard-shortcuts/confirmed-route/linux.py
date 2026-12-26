"""Rebuild both contestants and run one registered pair on native Linux."""
import argparse
import json
from pathlib import Path
import platform
from runpy import run_path
import shutil
import subprocess
import sys

from games import CASES, HERE, KEYBOARD, play_pair, recount

BENCH = HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def stage(root):
    previous = root / "selected"
    prepare = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    prepare(previous, notebook_release=read(HERE / "release.json"), keep_source_archive=True)
    (previous / "installed").symlink_to(previous / "source", target_is_directory=True)
    expected = read(BENCH / "submission-output/kaggle-save/packed-native/package.json")["native_helpers"]
    cells = read(previous / "sdcp-contest.ipynb")["cells"]
    helpers, = [cell for cell in cells if cell["id"] == "native-helpers"]
    build = "".join(helpers["source"]) + f"\nassert sorted(results) == {expected!r} and all(results.values())"
    subprocess.run([sys.executable, "-c", build], cwd=previous / "installed", check=True)
    kit = previous / "kit"
    candidate = root / "candidate"
    pkg = BENCH / "racing-health/racing-side-clearance"
    sys.path.insert(0, str(pkg))
    package = run_path(str(pkg / "release_package.py"))["package"]
    record = package(previous / "practice-source.tar.gz", kit, candidate, study=HERE,
                     test_pattern="test_confirmed_route.py")
    if record != read(HERE / "package.json"):
        raise ValueError("The installed package or test result differs from the frozen source")
    return previous, candidate, kit


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    cli.add_argument("root", type=lambda s: Path(s).resolve())
    a = cli.parse_args()
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise ValueError("This command measures native x86-64 Linux")
    a.root.mkdir(parents=True, exist_ok=False)
    evidence = a.root / "evidence"
    evidence.mkdir()
    selected, candidate, kit = stage(a.root)
    shutil.copyfile(candidate / "package.json", evidence / "package.json")
    library = (candidate / "installed/fifteen_walk_v1.so").read_bytes()
    if library[:6] != b"\x7fELF\x02\x01" or int.from_bytes(library[18:20], "little") != 62:
        raise ValueError("The rebuilt planner is not a native x86-64 ELF")
    from native import stage_upstream
    play_pair(a.case, a.root, kit, selected, candidate, stage_upstream(a.root))
    (a.root / (a.case + ".tar.gz")).replace(evidence / (a.case + ".tar.gz"))
    score = recount(a.case, a.root, kit, selected / "installed")
    shutil.copytree(a.root / a.case, evidence / a.case)
    subprocess.run([sys.executable, HERE / "trace.py", a.root / "games" / (a.case + "-trial/game"),
                    candidate, kit, evidence / "trace.json"], check=True)
    if not score["passed"]:
        raise SystemExit("The first-attempt pair was incomplete")
