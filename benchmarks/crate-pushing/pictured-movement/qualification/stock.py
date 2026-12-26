"""Play a frozen public release on the official four-game stock circuit."""
import argparse
import json
from pathlib import Path
from runpy import run_path
import shutil

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BENCH = STUDY.parents[1]
PREVIOUS = BENCH / "worded-game-starts/direction-bindings/sentences"


def stock(root, host):
    package = root / "package"
    pins = json.loads((STUDY / "release.json").read_bytes())
    run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"](package, notebook_release=pins)
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](package)
    (package / "installed").symlink_to("source", target_is_directory=True)
    shutil.copyfile(STUDY / "package.json", package / "package.json")
    evidence = root / "evidence"
    evidence.mkdir()
    standard = run_path(str(BENCH / "four-color-memory/visible-click-response/contest-selection/first-fade/qualify.py"))["standard"]
    standard(host, root/"stock", package/"kit", package, evidence, study=STUDY, reference=PREVIOUS)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("host", choices=("mac","ubuntu"))
    args=p.parse_args()
    stock(args.root.resolve(), args.host)
