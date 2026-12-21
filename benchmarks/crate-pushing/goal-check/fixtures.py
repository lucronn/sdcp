"""Validate and exercise the exact game sources from each served warehouse."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def verify(index):
    source = HERE / f"board-{index}-source.tar.gz"
    fixture = json.loads((HERE / f"fixture-{index}.json").read_bytes())
    files = fixture["games"]["original"]["files"]
    with tarfile.open(source) as archive, TemporaryDirectory() as tmp:
        assert sorted(archive.getnames()) == sorted(files)
        archive.extractall(tmp, filter="data")
        for name, digest in files.items():
            assert sha256((Path(tmp) / name).read_bytes()).hexdigest() == digest
        (Path(tmp) / "package.json").write_text('{"type":"module"}\n')
        subprocess.run(["node", str(HERE / "check_fixture.mjs"), tmp], check=True)


if __name__ == "__main__":
    for index in range(2):
        verify(index)
