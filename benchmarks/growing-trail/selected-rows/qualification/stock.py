"""Compare this release with the selected notebook on the four ordinary organizer games."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import shutil

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
SELECTED = BENCH / "crate-pushing/walking-cost/alternate-pushes/startup"

def run(root, local, *, study=HERE.parent, reference=SELECTED):
    evidence = root / "evidence"
    evidence.mkdir(parents=True, exist_ok=False)
    if local:
        kit, package, previous = local
        host = "mac"
    else:
        package = root / "package"
        stage = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
        stage(package, notebook_release=json.loads((study / "candidate.json").read_bytes()))
        run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](package)
        (package / "installed").symlink_to("source", target_is_directory=True)
        shutil.copyfile(study / "package.json", package / "package.json")
        host, kit, previous = "ubuntu", package / "kit", None
    standard = run_path(str(BENCH / "four-color-memory/visible-click-response/contest-selection/first-fade/qualify.py"))["standard"]
    standard(host, root / "stock", kit, package, evidence, previous, study=study, reference=reference)

if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--fifteen", action="store_true", help="Compare the whole-line Fifteen download with selected Snake")
    p.add_argument("--local", nargs=3, type=Path, metavar=("SDK","NOTEBOOK_PACKAGE","PREVIOUS_STOCK_ARCHIVE"))
    a = p.parse_args()
    study, reference = (BENCH / "numbered-tiles/line-clicks", HERE) if a.fifteen else (HERE.parent, SELECTED)
    run(a.root.resolve(), [p.resolve() for p in a.local] if a.local else None, study=study, reference=reference)
