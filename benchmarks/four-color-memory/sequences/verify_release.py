"""Rebuild the tested notebooks and score the original native Linux recordings."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

from capture import CASES, HERE, IDS, build, digest, read
from package import package
from run import unpack
from prepare import fetch, verified
from score import measure


def verify(root):
    root.mkdir(parents=True)
    sources=root/"sources"
    build(sources)
    archive=read(HERE/"archive.json")
    games=root/"games"
    games.mkdir()
    for case in (*CASES,"stock"):
        unpack(archive["games"][case],games/case)
    results=measure(games,read(HERE/"digits.json"))
    assert results==read(HERE/"results.json")
    for case in CASES:
        for role in IDS:
            subprocess.run([sys.executable,HERE/"replay.py",sources/role,sources/"kit",
                            games/case/(case+"-"+role)],check=True)
    selection=read(HERE/"selection.json")
    assert selection["promoted"]==results["qualified"]
    assert selection["selected"]==IDS["trial" if results["qualified"] else "release"]["notebook"]
    if results["qualified"]:
        tar=root/"practice-source.tar.gz"
        package(sources/"practice.tar.gz",tar)
        assert digest(tar)==selection["practice_source"]
        for name,path in (("practice",tar),("notebook",sources/"trial.ipynb")):
            remote=archive[name]
            assert path.stat().st_size==remote["bytes"]
            assert path.read_bytes()==verified(fetch(remote["url"]),remote["sha256"],path.name)
    print("Reproduced the six memory games, all stock comparisons and the selection.")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    args=cli.parse_args()
    verify(args.root.resolve())
