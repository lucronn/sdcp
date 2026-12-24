"""Build the practice runner from the selected contest release without changing its notebook."""
from argparse import ArgumentParser
from gzip import GzipFile
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
SOURCE = "457b339fad4498cd311a2b4b7e272ce74aee34cb394d84bc9a7ad20391659bd0"
NOTEBOOK = "5898db14e4b316c6aff796ada516a29fbbda87281f331b0bc5199e939b430b29"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build(archive, out):
    assert digest(archive) == SOURCE
    out.mkdir()
    source = out / "source"
    with tarfile.open(archive) as original:
        original.extractall(source, filter="data")
    for patch in ("runner.patch", "optional-frame.patch"):
        subprocess.run(["patch", "-p1", "-i", HERE / patch], cwd=source, check=True)
    book = out / "sdcp-contest.ipynb"
    subprocess.run([sys.executable, "build_submission.py", book], cwd=source, check=True)
    assert digest(book) == NOTEBOOK
    target = out / "practice-source.tar.gz"
    with target.open("xb") as stream, GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w|") as tar:
            for path in sorted(source.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    entry = tarfile.TarInfo(path.relative_to(source).as_posix())
                    entry.size = path.stat().st_size
                    entry.mode = path.stat().st_mode & 0o777
                    with path.open("rb") as f:
                        tar.addfile(entry, f)
    record = dict(base_release="first-matching-reader", base_source=SOURCE, notebook=NOTEBOOK,
                  patch=digest(HERE / "runner.patch"), optional_frame_patch=digest(HERE / "optional-frame.patch"),
                  source=digest(target))
    (out / "package.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.archive.resolve(), args.out.resolve())
