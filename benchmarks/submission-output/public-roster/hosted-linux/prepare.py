"""Stage only the files that match the distributed public competition kit and notebook."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent


def fetch(url):
    with urlopen(
        Request(url, headers={"User-Agent": "SDCP-stock-practice"}), timeout=100
    ) as response:
        return response.read()


def verified(data, digest, name):
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected bytes in {name}")
    return data


def stage_kit(kit, pins, local_archive=None):
    url = (
        "https://codeload.github.com/YohanJaya/generalist-gaming-agent/tar.gz/"
        + pins["commit"]
    )
    blob = local_archive.read_bytes() if local_archive else fetch(url)
    with tarfile.open(fileobj=BytesIO(blob)) as tar:
        files = {m.name.partition("/")[2]: m for m in tar if m.isfile()}
        for name, digest in pins["files"].items():
            dest = kit / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(
                verified(tar.extractfile(files[name]).read(), digest, name)
            )


def stage(root, local_archive=None, *, notebook_release=None, keep_source_archive=False):
    pins = json.loads((HERE / "inputs.json").read_bytes())
    if notebook_release is not None:
        pins.update({key: notebook_release[key] for key in ("release", "notebook", "source")})
    assets = notebook_release or {}
    root.mkdir(parents=True, exist_ok=False)
    stage_kit(root / "kit", pins, local_archive)
    release = (
        "https://github.com/lucronn/sdcp/releases/download/" + pins["release"] + "/"
    )
    book = root / "sdcp-contest.ipynb"
    book.write_bytes(verified(fetch(release + assets.get("notebook_asset", book.name)), pins["notebook"], book.name))
    package = verified(
        fetch(release + assets.get("source_asset", "practice-source.tar.gz")),
        pins["source"],
        "practice-source.tar.gz",
    )
    if keep_source_archive:
        (root / "practice-source.tar.gz").write_bytes(package)
    with tarfile.open(fileobj=BytesIO(package)) as tar:
        tar.extractall(root / "source", filter="data")
    rebuilt = root / "rebuilt.ipynb"
    subprocess.run(
        [sys.executable, "build_submission.py", rebuilt],
        cwd=root / "source",
        check=True,
    )
    assert rebuilt.read_bytes() == book.read_bytes()
    stage = {
        "notebook": pins["notebook"],
        "source": pins["source"],
        "sdk_commit": pins["commit"],
        "verified_files": len(pins["files"]),
        "game_assets": sum(n.startswith("assets/") for n in pins["files"]),
        "agent": sha256((root / "source/agent.py").read_bytes()).hexdigest(),
    }
    (root / "stage.json").write_text(json.dumps(stage, indent=2) + "\n")
    print(stage)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--local-archive", type=Path)
    cli.add_argument("--release-file", type=Path)
    args = cli.parse_args()
    release = json.loads(args.release_file.read_bytes()) if args.release_file else None
    stage(args.root.resolve(), args.local_archive, notebook_release=release)
