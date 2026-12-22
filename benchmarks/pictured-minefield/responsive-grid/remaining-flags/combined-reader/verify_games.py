"""Rebuild the combined notebook, rescore the eight Ubuntu and two Mac games, and check the last board."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FLAGS = HERE.parent


def read(file):
    return json.loads(file.read_bytes())


def run(file, *args):
    return json.loads(subprocess.check_output([sys.executable, file, *args]))


def verify(asset):
    meta = read(HERE / "release-assets.json")[asset.name]
    assert asset.stat().st_size == meta["bytes"] and sha256(asset.read_bytes()).hexdigest() == meta["sha256"]
    with TemporaryDirectory() as folder:
        work = Path(folder)
        subprocess.run(["tar", "-xf", asset, "-C", work], check=True)
        source = work / "source"
        with tarfile.open(work / "practice-source.tar.gz") as archive:
            archive.extractall(source, filter="data")
        rebuilt = work / "rebuilt.ipynb"
        subprocess.run([sys.executable, "build_submission.py", rebuilt], cwd=source, check=True)
        assert rebuilt.read_bytes() == (work / "sdcp-contest.ipynb").read_bytes()
        assert sha256(rebuilt.read_bytes()).hexdigest() == read(HERE / "builds.json")["trial"]["notebook"]
        for name, checker in (("counted-endgame", "check_endgame.py"), ("pressed-flag", "check_press.py")):
            study = FLAGS / name
            for case, saved in read(study / "linux-games.json").items():
                score = run(study / checker, work / name / "cameras", case)
                assert score == {k: v for k, v in saved.items() if k != "url"}
        camera = work / "mac/cameras"
        fresh = run(FLAGS / "counted-endgame/check_endgame.py", camera, "k", "--study", HERE)
        assert fresh == read(HERE / "fresh-game.json")
        relay = run(FLAGS / "unchanged-squares/relay.py", camera / "k")
        assert {k: relay[k] for k in ("received", "comparable", "matched_groups")} == read(HERE / "fresh-clock.json")
        assert run(HERE / "last_clues.py", source, camera / "k/trial/game.tar.gz") == read(HERE / "last-clues.json")
    print("Rebuilt the combined notebook, rescored all ten games and reproduced the three possible endings.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("download", type=Path)
    verify(cli.parse_args().download.resolve())
