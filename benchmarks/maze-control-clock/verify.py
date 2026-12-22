"""Download the original Linux games, verify their contents, and reproduce the published clocks."""

import json
import shutil
import subprocess
import sys
import tarfile
from hashlib import file_digest
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
BASE = "https://github.com/lucronn/sdcp/releases/download/"


def digest(file):
    with file.open("rb") as body:
        return file_digest(body, "sha256").hexdigest()


def fetch(folder, tag, name, checksum):
    destination = folder / name
    if destination.is_file() and digest(destination) == checksum:
        return destination
    temporary = destination.with_suffix(destination.suffix + ".part")
    with (
        urlopen(
            Request(
                BASE + tag + "/" + name, headers={"User-Agent": "sdcp-public-benchmark"}
            ),
            timeout=90,
        ) as remote,
        temporary.open("wb") as out,
    ):
        shutil.copyfileobj(remote, out)
    if digest(temporary) != checksum:
        raise ValueError(f"Different download for {name}")
    temporary.replace(destination)
    return destination


def unpack(archive, folder):
    folder.mkdir(parents=True, exist_ok=True)
    with subprocess.Popen(
        ["zstd", "-q", "-dc", archive], stdout=subprocess.PIPE
    ) as process:
        with tarfile.open(fileobj=process.stdout, mode="r|") as tar:
            tar.extractall(folder, filter="data")
        while process.stdout.read(1 << 20):
            pass
        if process.wait():
            raise RuntimeError("Zstandard could not read the game archive")


def verify(root):
    root.mkdir(parents=True, exist_ok=True)
    pins = json.loads((HERE / "identity.json").read_bytes())
    catalog = json.loads((HERE / "archives.json").read_bytes())
    source = root / "source"
    package = fetch(
        root,
        "flight-closing-receipts",
        "practice-source.tar.gz",
        pins["practice_source"],
    )
    with tarfile.open(package) as tar:
        tar.extractall(source, filter="data")
    book = root / "rebuilt.ipynb"
    subprocess.run(
        [sys.executable, source / "build_submission.py", book], cwd=source, check=True
    )
    assert digest(book) == pins["notebook"]
    originals = root / "originals"
    for arch, item in catalog.items():
        file = fetch(root, "maze-control-clock-evidence", item["name"], item["sha256"])
        unpack(file, originals / arch)
    subprocess.run([sys.executable, HERE / "clock.py", originals, source], check=True)


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
