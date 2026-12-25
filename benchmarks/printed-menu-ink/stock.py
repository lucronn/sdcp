"""Install the downloadable notebook and compare all four organizer games with its parent."""
from pathlib import Path
from runpy import run_path
import shutil
import sys

from build import BENCH, HERE, PARENT, read


def run(root, study=HERE, reference=PARENT):
    root.mkdir()
    package = root/"package"
    run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"](
        package, notebook_release=read(study/"release.json"))
    run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"](package)
    (package/"installed").symlink_to("source", target_is_directory=True)
    shutil.copyfile(study/"package.json",package/"package.json")
    evidence = root/"evidence"
    evidence.mkdir()
    qualify = BENCH/"four-color-memory/visible-click-response/contest-selection/first-fade/qualify.py"
    run_path(str(qualify))["standard"]("ubuntu",root/"stock",package/"kit",package,evidence,study=study,reference=reference)


if __name__=="__main__":
    study = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE
    run(Path(sys.argv[1]).resolve(), study, HERE if study != HERE else PARENT)
