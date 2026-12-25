"""Install the downloadable notebook and compare all four organizer games with its parent."""
from pathlib import Path
from runpy import run_path
import shutil
import sys

from build import BENCH, HERE, PARENT, read


def run(root):
    root.mkdir()
    package = root/"package"
    run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"](
        package, notebook_release=read(HERE/"release.json"))
    run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"](package)
    (package/"installed").symlink_to("source", target_is_directory=True)
    shutil.copyfile(HERE/"package.json",package/"package.json")
    evidence = root/"evidence"
    evidence.mkdir()
    qualify = BENCH/"four-color-memory/visible-click-response/contest-selection/first-fade/qualify.py"
    run_path(str(qualify))["standard"]("ubuntu",root/"stock",package/"kit",package,evidence,study=HERE,reference=PARENT)


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
