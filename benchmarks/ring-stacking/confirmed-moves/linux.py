"""Rebuild the frozen revision and retain all three Ubuntu game records."""
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent.parent


def main(root):
    base = root / "original"
    pins = json.loads((HERE.parent / "package.json").read_bytes())
    prepare = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    prepare(base, notebook_release={**pins, "release": "pictured-ring-stacks"}, keep_source_archive=True)
    build = run_path(str(HERE / "build.py"))["build"]
    receipt = build(base / "practice-source.tar.gz", base / "kit", root / "build")
    if receipt != json.loads((HERE / "package.json").read_bytes()):
        raise ValueError("The Ubuntu package differs from the frozen notebook")
    out = root / "evidence"
    out.mkdir()
    (out / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    play = run_path(str(HERE / "play.py"))["run"]
    play(base / "source", base / "kit", base / "sdcp-contest.ipynb", root / "build/sdcp-contest.ipynb", root / "games")
    pack = run_path(str(HERE / "evidence.py"))["evidence"]
    cards = pack(out / "ubuntu-confirmed-games.tar.gz", root / "games")
    (out / "ubuntu-results.json").write_text(json.dumps(cards, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
