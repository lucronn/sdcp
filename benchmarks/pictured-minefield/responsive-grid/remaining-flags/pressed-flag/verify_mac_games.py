"""Rebuild the three practice notebooks and rescore the six original Mac games."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def verify(download):
    asset = read(HERE / "release-assets.json")[download.name]
    if download.stat().st_size != asset["bytes"] or sha256(download.read_bytes()).hexdigest() != asset["sha256"]:
        raise ValueError("The download differs from the recorded archive")
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        subprocess.run(["tar", "-xf", download, "-C", root], check=True)
        for study in ("dotted-hint-zero", "counted-endgame", "pressed-flag"):
            run = root / study
            source = run / "source"
            with tarfile.open(run / "practice-source.tar.gz") as archive:
                archive.extractall(source, filter="data")
            rebuilt = run / "rebuilt.ipynb"
            subprocess.run([sys.executable, "build_submission.py", rebuilt], cwd=source, check=True)
            saved = (run / "sdcp-contest.ipynb").read_bytes()
            assert saved == rebuilt.read_bytes()
            assert sha256(saved).hexdigest() == read(HERE.parent / study / "builds.json")["trial"]["notebook"]
        for study, case, output, checker in (
            ("counted-endgame", "f", "mac-game.json", "check_endgame.py"),
            ("pressed-flag", "f", "mac-game.json", "check_press.py"),
            ("pressed-flag", "j", "mac-fresh.json", "check_press.py"),
        ):
            public = HERE.parent / study
            scores = json.loads(subprocess.check_output(
                [sys.executable, public / checker, root / study / "captures", case]
            ))
            assert scores == read(public / output), f"{study} {case} differs from the scorecard"
    print("Rebuilt all three notebooks and reproduced the six original Mac game results.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("download", type=Path)
    verify(cli.parse_args().download.resolve())
