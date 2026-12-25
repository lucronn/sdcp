"""Rebuild and play the held-out physical handoff on native Ubuntu."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from match import HERE, PADDLE, PINS, play


def main(root):
    root.mkdir()
    parent = root/"parent"
    bench = PADDLE.parent
    stage = run_path(str(bench/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(parent,notebook_release=dict(release="paddle-at-the-wall",notebook=PINS["selected"],source=PINS["source"]),
          keep_source_archive=True)
    trial = root/"trial"
    subprocess.run([sys.executable,HERE/"build.py",parent/"practice-source.tar.gz",parent/"kit",trial],check=True)
    assert (trial/"package.json").read_bytes() == (HERE/"package.json").read_bytes()
    games = root/"games"
    play(games,parent/"kit",trial/"installed",parent/"sdcp-contest.ipynb",trial/"sdcp-contest.ipynb",None,["handoff"],1)
    output = root/"evidence"
    output.mkdir()
    archive = run_path(str(bench/"mixed-practice-roster/evidence.py"))["archive"]
    for role in ("selected","trial"):
        name="handoff-"+role
        print(archive(games/name,output/("ubuntu-"+name+".tar.gz")))
    (output/"fixtures.json").write_bytes((games/"fixtures.json").read_bytes())


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
