"""Run the frozen download on the four stock public games and in both save layouts."""
from pathlib import Path
from runpy import run_path
import shutil
import sys

from play import BENCH, HERE, HOST, PARENT, read


def check(root, study):
    pack = root / "trial"
    run_path(str(HOST / "prepare.py"))["stage"](pack, notebook_release=read(study/"release.json"))
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](pack)
    (pack/"installed").symlink_to("source",target_is_directory=True)
    shutil.copyfile(study/"package.json", pack/"package.json")
    evidence = root/"evidence"
    evidence.mkdir()
    circuit = BENCH/"four-color-memory/visible-click-response/contest-selection/first-fade/qualify.py"
    run_path(str(circuit))["standard"]("ubuntu", root/"stock", pack/"kit", pack, evidence,
                                      study=study, reference=PARENT)


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), HERE/"sentences" if "--sentences" in sys.argv[2:] else HERE)
