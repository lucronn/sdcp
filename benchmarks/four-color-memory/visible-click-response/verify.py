"""Recompute the published scores from the downloaded original game recordings."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from audit_runs import HERE, score


def verify(archives):
    expected = json.loads((HERE/"archives.json").read_bytes())
    for host, cases in (("mac", ["may-easy","may-hard","november-hard"]), ("ubuntu", ["may-easy","may-hard"])):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            for case in cases:
                name = f"{host}-{case}.tar.xz"
                path = archives / name
                assert sha256(path.read_bytes()).hexdigest() == expected[name]["sha256"]
                with tarfile.open(path) as archive:
                    archive.extractall(directory, filter="data")
            result = score(directory, cases)
            # JSON serializes the independently located pad boxes using string level keys.
            assert json.loads(json.dumps(result)) == json.loads((HERE/f"{host}.json").read_bytes())
            print(host, [(case, pair["previous"]["verified_rounds"], pair["trial"]["verified_rounds"])
                         for case, pair in result.items()])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archives",type=Path)
    verify(parser.parse_args().archives)
