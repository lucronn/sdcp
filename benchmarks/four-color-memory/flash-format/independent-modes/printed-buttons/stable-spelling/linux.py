"""Build both public notebooks and retain organizer cameras for independent scoring."""
from pathlib import Path
from runpy import run_path
import shutil
import sys

from build import BENCH, HERE, build
from games_check import FIXTURES, PREVIOUS, games, play
from pack_games import pack


def hosted(mode, root):
    previous, trial = root / "previous", root / "trial"
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    stage = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(previous, notebook_release=games.read(PREVIOUS / "release.json"), keep_source_archive=True)
    kit = previous / "kit"
    result = build(previous / "practice-source.tar.gz", kit, trial)
    assert result == games.read(HERE / "package.json")
    if mode == "stock":
        standard = run_path(str(games.REFERENCE / "qualify.py"))["standard"]
        standard("ubuntu", root / "stock", kit, trial, evidence, study=HERE, reference=games.SELECTED)
        return
    if mode not in FIXTURES:
        raise ValueError(mode)
    recordings = root / "games"
    try:
        play(recordings, kit, previous, trial, mode)
        print(pack(recordings, evidence / (mode + ".tar.gz"), [mode]))
    finally:
        for role in ("previous", "trial"):
            log = recordings / mode / (role + ".log")
            if log.exists():
                shutil.copyfile(log, evidence / log.name)


if __name__ == "__main__":
    hosted(sys.argv[1], Path(sys.argv[2]).resolve())
