"""Recheck both native game pairs and the experimental notebook from the downloadable files."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from outcomes import report
from relay import compare

HERE = Path(__file__).resolve().parent


def verify(package, baseline_package):
    manifest = json.loads((HERE / "release-assets.json").read_bytes())
    parent = json.loads((HERE.parent / "first-numbered-frame/release-assets.json").read_bytes())
    for path, info in ((package, manifest["unchanged-squares-study.tar.zst"]),
                       (baseline_package, parent["practice-source.tar.gz"])):
        assert path.stat().st_size == info["bytes"] and sha256(path.read_bytes()).hexdigest() == info["sha256"]
    expected = json.loads((HERE / "linux-games.json").read_bytes())
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        subprocess.run(["tar","-xf",package,"-C",root],check=True)
        for source, dest in ((root / "practice-source.tar.gz", root / "candidate"),
                             (baseline_package, root / "previous")):
            with tarfile.open(source) as archive:
                archive.extractall(dest, filter="data")
        book = root / "rebuilt.ipynb"
        subprocess.run([sys.executable,"build_submission.py",book],cwd=root / "candidate",check=True)
        assert book.read_bytes() == (root / "sdcp-contest.ipynb").read_bytes()
        assert sha256(book.read_bytes()).hexdigest() == json.loads((HERE / "builds.json").read_bytes())["trial"]["notebook"]
        boards = report(HERE,root/"cameras",root/"previous",root/"candidate","cf")["boards"]
        for case in "cf":
            capture = root / "cameras" / case
            stored = expected[case]
            assert boards[case] == stored["board"]
            assert json.loads((capture/"replay.json").read_bytes()) == stored["clock"]
            assert compare(capture)["matched_groups"] == stored["matched_relay"]
    print("Rebuilt the notebook and reproduced both native game pairs and matched relay distributions.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("download", type=Path)
    cli.add_argument("previous_source", type=Path)
    args = cli.parse_args()
    verify(args.download.resolve(), args.previous_source.resolve())
