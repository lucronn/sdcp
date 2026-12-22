"""Replay the seven Linux Minesweeper recordings used to select the preceding notebook."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "multiple-frogs"))
from replay import replay


def measure(source, kit, five, latest, notebook_sha=None):
    build = notebook_sha or json.loads((HERE / "builds.json").read_bytes())["trial"]["notebook"]
    predecessor = HERE.parents[2] / "pictured-minefield/responsive-grid/remaining-flags/combined-qualification"
    old = json.loads((predecessor / "five-originals.json").read_bytes())["trial"]["boards"]
    stable = json.loads((predecessor / "builds.json").read_bytes())["trial"]["notebook"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        notebook = root / "practice.ipynb"
        subprocess.run([sys.executable, "build_submission.py", notebook], cwd=source, check=True)
        assert sha256(notebook.read_bytes()).hexdigest() == build
        results = {}
        for case in "abcdefl":
            camera = (five if case in old else latest) / case / "trial"
            meta = json.loads((camera / "gateway.json").read_bytes())
            archive = camera / "game.tar.gz"
            digest = sha256(archive.read_bytes()).hexdigest()
            assert digest == meta["archive_sha256"]
            if case in old:
                assert digest == old[case]["camera_sha256"] and old[case]["matched"] == 299
            else:
                assert meta["notebook"] == stable
            directory = root / case
            with tarfile.open(archive) as pack:
                pack.extractall(directory, filter="data")
            result = replay(source, kit, directory)
            results[case] = {**result, "camera_sha256": digest}
    return {"notebook": build, "boards": results}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "five", "latest"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--notebook-sha")
    args = cli.parse_args()
    result = measure(args.source.resolve(), args.kit.resolve(), args.five.resolve(), args.latest.resolve(),
                     args.notebook_sha)
    print(json.dumps(result, indent=2))
