"""Rebuild both host scorecards from the original, pinned release archives."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from measure import measure, read_json
from play import HERE


def verify(assets):
    for item in read_json(HERE/"archives.json"):
        path = assets/item["name"]
        assert path.stat().st_size == item["bytes"] and sha256(path.read_bytes()).hexdigest() == item["sha256"]
    for host in ("mac","ubuntu-first","ubuntu"):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with tarfile.open(assets/(host+"-cameras.tar.gz")) as archive:
                archive.extractall(root,filter="data")
            result = measure(root)
            assert result == read_json(HERE/(host+".json"))
            print(host,result["ordinary"],result["registered_gain"])


if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("assets",type=Path)
    verify(p.parse_args().assets)
