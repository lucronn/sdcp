"""Recheck whole games on Ubuntu and the stock circuit of the downloadable candidate."""
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

from live import BENCH, HERE, HOST, SELECTED, read


def run(root, task):
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    stage = run_path(str(HOST / "prepare.py"))["stage"]
    for role, study in (("previous", SELECTED), ("trial", HERE)):
        if task == "stock" and role == "previous":
            continue
        package = root / role
        stage(package, notebook_release=read(study/"release.json"))
        if task == "full-games":
            subprocess.run([sys.executable, HERE/"full_games.py", role, package, evidence], check=True)
        else:
            run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"](package)
            (package/"installed").symlink_to("source",target_is_directory=True)
            shutil.copyfile(HERE/"package.json",package/"package.json")
            qualify = BENCH/"four-color-memory/visible-click-response/contest-selection/first-fade/qualify.py"
            run_path(str(qualify))["standard"]("ubuntu",root/"stock",package/"kit",package,evidence,
                                              study=HERE,reference=SELECTED)


if __name__ == "__main__":
    root, task = sys.argv[1:]
    if task not in ("stock","full-games"):
        raise ValueError(task)
    run(Path(root).resolve(), task)
