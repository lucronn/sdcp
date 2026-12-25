"""Rebuild and play the held-out physical handoff on native Ubuntu."""
import json
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from match import HERE, PADDLE, PINS, play


def main(root, stock=False, steady=False):
    root.mkdir()
    parent = root/"parent"
    bench = PADDLE.parent
    study = HERE/"steady" if steady else HERE
    pins = json.loads((study/"pins.json").read_bytes())
    stage = run_path(str(bench/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(parent,notebook_release=dict(release="paddle-at-the-wall",notebook=PINS["selected"],source=PINS["source"]),
          keep_source_archive=True)
    trial = root/"trial"
    subprocess.run([sys.executable,HERE/"build.py",parent/"practice-source.tar.gz",parent/"kit",trial,study],check=True)
    assert (trial/"package.json").read_bytes() == (study/"package.json").read_bytes()
    output = root/"evidence"
    output.mkdir()
    archive = run_path(str(bench/"mixed-practice-roster/evidence.py"))["archive"]
    if stock:
        circuit = root/"stock"
        subprocess.run([sys.executable,PADDLE/"changed-outlines/rail-scanlines/stock.py",circuit,
                        "--kit",parent/"kit","--candidate",trial,"--expected-notebook",pins["trial"],"--saves"],check=True)
        print(archive(circuit/"records",output/"ubuntu-stock.tar.gz"))
        return
    games = root/"games"
    play(games,parent/"kit",trial/"installed",parent/"sdcp-contest.ipynb",trial/"sdcp-contest.ipynb",None,["handoff"],1,pins)
    for role in ("selected","trial"):
        name="handoff-"+role
        print(archive(games/name,output/("ubuntu-"+name+".tar.gz")))
    (output/"fixtures.json").write_bytes((games/"fixtures.json").read_bytes())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("--stock",action="store_true")
    cli.add_argument("--steady",action="store_true")
    args = cli.parse_args()
    main(args.root.resolve(),args.stock,args.steady)
