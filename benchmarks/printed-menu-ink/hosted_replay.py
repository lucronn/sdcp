"""Rebuild the public downloads and repeat the opening with just the new brief parser."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
import sys
import tarfile
from urllib.request import urlopen

from build import BENCH, CLOCK, HERE, PARENT, read
from replay_opening import replay


def fetch(url,path,expected):
    with urlopen(url,timeout=90) as f:
        path.write_bytes(f.read())
    assert sha256(path.read_bytes()).hexdigest()==expected


def run(root):
    root.mkdir()
    out=root/"evidence"
    out.mkdir()
    base="https://github.com/lucronn/sdcp/releases/download/"
    stage=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    trial=root/"candidate"
    release=read(HERE/"release.json")
    stage(trial,notebook_release=release)
    old=read(PARENT/"release.json")
    parent_book=root/"parent.ipynb"
    fetch(base+old["release"]+"/sdcp-contest.ipynb",parent_book,old["notebook"])
    archive=root/"clock-source.tar.gz"
    fetch(base+"mac-stock-clock-comparison/practice-source.tar.gz",archive,read(CLOCK/"package.json")["source"])
    cameras=root/"game-cameras.tar.gz"
    fetch(base+release["release"]+"/game-cameras.tar.gz",cameras,read(HERE/"game-archive.json")["sha256"])
    with tarfile.open(cameras) as bundle:
        bundle.extractall(root/"cameras",filter="data")
    replay(root/"cameras",trial/"source",trial/"kit",parent_book,trial/"sdcp-contest.ipynb",archive,root/"replay")
    shutil.copyfile(root/"replay/ablation.json",out/"ablation.json")
    for p in (root/"replay").glob("*/server.log"):
        shutil.copyfile(p,out/(p.parent.name+".log"))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
