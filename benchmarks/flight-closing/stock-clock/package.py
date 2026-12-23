"""Rebuild the downloadable practice package from its frozen public source archive."""
from argparse import ArgumentParser
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
PATCHED = {"practice_hud.py","practice_notebook.py"}
ADDED = "tests/test_flight_balance_pictures.py"


def build(parent, destination):
    pin = json.loads((HERE.parents[1]/"first-person-maze/opening-bounds/stock-clock/inputs.json").read_bytes())["source"]
    assert sha256(parent.read_bytes()).hexdigest() == pin
    with TemporaryDirectory() as temp, tarfile.open(parent) as original:
        root = Path(temp)
        original.extractall(root,filter="data")
        subprocess.run(["patch","-s","-p1","-i",HERE/"practice.patch"],cwd=root,check=True)
        assert ADDED not in original.getnames()
        with destination.open("xb") as raw, GzipFile(fileobj=raw,filename="",mode="wb",mtime=0) as zipped:
            with tarfile.open(fileobj=zipped,mode="w",format=tarfile.GNU_FORMAT) as archive:
                for item in original:
                    data = original.extractfile(item) if item.isfile() else None
                    if item.name in PATCHED:
                        revised = (root/item.name).read_bytes()
                        data = BytesIO(revised)
                        item.size = len(revised)
                    archive.addfile(item,data)
                test = (root/ADDED).read_bytes()
                item = tarfile.TarInfo(ADDED)
                item.size = len(test)
                archive.addfile(item,BytesIO(test))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("parent",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    build(args.parent,args.output)
