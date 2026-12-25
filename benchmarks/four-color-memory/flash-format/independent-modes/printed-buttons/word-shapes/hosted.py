"""Rebuild the trial from the selected public release on a native Ubuntu runner."""
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
from zipfile import ZipFile

from games import HERE, BENCH, SELECTED, REFERENCE, CASES, read, run, score
from score_cards import compare


def hosted(mode, root, *, followup=False):
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    old, trial = root / "previous", root / "trial"
    stage = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(old, notebook_release=read(SELECTED/"release.json"), keep_source_archive=True)
    kit = old/"kit"
    study = HERE/"other-button" if followup else HERE
    build = [sys.executable,HERE/"build.py",old/"practice-source.tar.gz",kit]
    subprocess.run([*build,trial, *(["--other-button"] if followup else [])],check=True)
    assert read(trial/"package.json") == read(study/"package.json")
    if mode == "stock":
        run_path(str(REFERENCE/"qualify.py"))["standard"]("ubuntu",root/"stock",kit,trial,evidence,
                                                         study=study,reference=SELECTED)
        return
    if (followup and mode not in CASES) or (not followup and mode != "fresh"):
        raise ValueError(mode)
    baseline = old
    if followup:
        baseline = root/"first-reader"
        subprocess.run([*build,baseline],check=True)
        assert read(baseline/"package.json") == read(HERE/"package.json")
    else:
        (old/"installed").symlink_to(old/"source",target_is_directory=True)
    screens = root/"screens"
    with ZipFile(HERE/"held-out-pictures.zip") as archive:
        archive.extractall(screens)
    compare(screens,baseline,trial,kit,evidence/"ubuntu-cards.json")
    games = root/"games"
    try:
        only = mode if followup else None
        run(games,kit,baseline,trial,None,followup=followup,only=only)
        score(games,evidence/"ubuntu-games.json",followup=followup,only=only)
    finally:
        archive = run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"]
        for case in CASES:
            for role in ("previous","trial"):
                camera = games/case/role
                if (camera/"practice.json").exists():
                    archive(camera,evidence/(case+"-"+role+".tar.gz"))
                if camera.with_suffix(".log").exists():
                    shutil.copyfile(camera.with_suffix(".log"),evidence/(case+"-"+role+".log"))


if __name__ == "__main__":
    hosted(sys.argv[1],Path(sys.argv[2]).resolve(),followup="--other-button" in sys.argv[3:])
