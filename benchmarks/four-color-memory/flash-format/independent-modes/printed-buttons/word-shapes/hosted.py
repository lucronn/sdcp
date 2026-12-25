"""Rebuild the trial from the selected public release on a native Ubuntu runner."""
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
from zipfile import ZipFile

from games import HERE, BENCH, SELECTED, REFERENCE, CASES, cases_for, read, run, score
from score_cards import compare


def hosted(mode, root, *, followup=False, per_word=False):
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    old, trial = root / "previous", root / "trial"
    stage = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(old, notebook_release=read(SELECTED/"release.json"), keep_source_archive=True)
    kit = old/"kit"
    study = HERE/"other-button/per-word" if per_word else (HERE/"other-button" if followup else HERE)
    build = [sys.executable,HERE/"build.py",old/"practice-source.tar.gz",kit]
    flags = ["--per-word"] if per_word else (["--other-button"] if followup else [])
    subprocess.run([*build,trial,*flags],check=True)
    assert read(trial/"package.json") == read(study/"package.json")
    if mode == "stock":
        run_path(str(REFERENCE/"qualify.py"))["standard"]("ubuntu",root/"stock",kit,trial,evidence,
                                                         study=study,reference=SELECTED)
        return
    paired = followup or per_word
    if (paired and mode not in cases_for(followup,per_word)) or (not paired and mode != "fresh"):
        raise ValueError(mode)
    baseline = old
    if paired:
        baseline = root/"first-reader"
        subprocess.run([*build,baseline, *(["--other-button"] if per_word else [])],check=True)
        parent = HERE/"other-button" if per_word else HERE
        assert read(baseline/"package.json") == read(parent/"package.json")
    else:
        (old/"installed").symlink_to(old/"source",target_is_directory=True)
    screens = root/"screens"
    with ZipFile(HERE/"held-out-pictures.zip") as archive:
        archive.extractall(screens)
    compare(screens,baseline,trial,kit,evidence/"ubuntu-cards.json")
    games = root/"games"
    try:
        only = mode if paired else None
        run(games,kit,baseline,trial,None,followup=followup,per_word=per_word,only=only)
        score(games,evidence/"ubuntu-games.json",followup=followup,per_word=per_word,only=only)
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
    hosted(sys.argv[1],Path(sys.argv[2]).resolve(),followup="--other-button" in sys.argv[3:],per_word="--per-word" in sys.argv[3:])
