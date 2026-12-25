"""Rebuild the candidate and exercise its normal Ubuntu entry and reflected court."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from courts import HERE, PINS, play
from evidence import BENCH, PREVIOUS, pack


def main(root):
    root.mkdir()
    prep=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    parent=root/"parent"
    wall_pins=json.loads((HERE.parent/"pins.json").read_bytes())
    prep["stage"](parent,notebook_release=dict(release="two-paddle-rally",notebook=wall_pins["previous"],
                                               source=wall_pins["parent_source"]),keep_source_archive=True)
    kit,trial=parent/"kit",root/"trial"
    subprocess.run([sys.executable,HERE.parent/"build.py",parent/"practice-source.tar.gz",kit,trial],check=True)
    assert (trial/"package.json").read_bytes()==(HERE.parent/"package.json").read_bytes()
    selected=root/"selected.ipynb"
    selected.write_bytes(prep["verified"](prep["fetch"]("https://github.com/lucronn/sdcp/releases/download/"+
                         PINS["selected"]["release"]+"/sdcp-contest.ipynb"),PINS["selected"]["notebook"],"selected"))
    subprocess.run([sys.executable,PREVIOUS/"stock.py",root/"stock","--kit",kit,"--candidate",trial,
                    "--expected-notebook",PINS["trial"]["notebook"],"--saves"],check=True)
    play(root/"games",kit,trial/"installed",selected,trial/"sdcp-contest.ipynb",None,["mirrored-inverted"],workers=1)
    output=root/"evidence"
    output.mkdir()
    print(pack(root,"ubuntu",output/"qualification-ubuntu.tar.gz"))


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
