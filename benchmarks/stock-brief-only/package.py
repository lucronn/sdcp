"""Build the practice source download from the pinned public parent release."""

import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def build(parent, dest):
    pins = json.loads((HERE / "inputs.json").read_text())
    assert sha256(parent.read_bytes()).hexdigest() == pins["source"]
    with TemporaryDirectory() as tmp, tarfile.open(parent) as original:
        runner = Path(tmp) / "practice_notebook.py"
        runner.write_bytes(original.extractfile(runner.name).read())
        subprocess.run(["patch", "-s", "-p1", "-i", str(HERE / "practice.patch")], cwd=tmp, check=True)
        patched = runner.read_bytes()
        assert sha256(patched).hexdigest() == pins["runner"]
        test_name = "tests/test_practice_labels.py"
        assert test_name not in original.getnames()
        with dest.open("xb") as raw, gzip.GzipFile(fileobj=raw, filename="", mode="wb", mtime=0) as zipped:
            with tarfile.open(fileobj=zipped, mode="w", format=tarfile.GNU_FORMAT) as archive:
                for item in original:
                    data = None
                    if item.isfile():
                        data = original.extractfile(item)
                        if item.name == runner.name:
                            data = BytesIO(patched)
                            item.size = len(patched)
                    archive.addfile(item, data)
                test = (HERE / "test_labels.py").read_bytes()
                item = tarfile.TarInfo(test_name)
                item.size = len(test)
                archive.addfile(item, BytesIO(test))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("parent", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    build(args.parent, args.output)
