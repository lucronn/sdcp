"""Rebuild the selected public release and rehearse its Kaggle-returned bytes on original cameras."""
from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
MIXED = BENCH / "mixed-practice-roster"
MOTION = BENCH / "unfamiliar-paddle/two-paddle-rally/at-wall/control-motion"
TAG = "paddle-key-feedback"
PREVIOUS = "paddle-at-the-wall"


def asset(root, tag, filename, expected):
    target = root / filename
    url = f"https://github.com/lucronn/sdcp/releases/download/{tag}/{filename}"
    if not target.exists():
        with urlopen(Request(url, headers={"User-Agent": "SDCP-episode-rehearsal"}), timeout=120) as source:
            with target.open("xb") as output:
                shutil.copyfileobj(source, output)
    with target.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Different public asset {target}")
    return target


def main(root, assets, release=None, saved=None):
    root.mkdir(parents=True, exist_ok=False)
    assets.mkdir(parents=True, exist_ok=True)
    read = lambda p: json.loads(p.read_bytes())
    hosted = read(saved) if saved is not None else read(MOTION / "steady/kaggle-check.json")["save"]
    package = root / "package"
    hashes = read(MOTION / "archives.json")
    prepare = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))
    pins = read(release) if release is not None else {
        "release": TAG, "notebook": hosted["release_notebook"], "source": hashes["practice-source.tar.gz"]["sha256"]
    }
    if pins["notebook"] != hosted["release_notebook"]:
        raise ValueError("The alternate release and private save identify different notebooks")
    prepare["stage"](package, notebook_release=pins)
    released = package / "sdcp-contest.ipynb"
    # Kaggle's returned JSON joins source lines and strips whitespace between fields.
    document = read(released)
    for cell in document["cells"]:
        cell["source"] = "".join(cell["source"])
    wire = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode()
    if sha256(wire).hexdigest() != hosted["returned_sha256"]:
        raise ValueError("Reconstruction differs from the actual notebook that Kaggle returned")
    returned = root / "returned.ipynb"
    returned.write_bytes(wire)
    receipt = root / "hosted.json"
    receipt.write_text(json.dumps(hosted))
    previous = asset(assets, PREVIOUS, "sdcp-contest.ipynb", read(MOTION / "steady/pins.json")["selected"])
    base = asset(assets, "mixed-practice-roster", "mac.tar.gz", read(MIXED / "archives.json")["mac.tar.gz"]["sha256"])
    delta_name = "mac-context.tar.gz"
    delta = asset(assets, "mixed-camera-replay", delta_name,
                  read(MIXED / "complete-camera/archives.json")[delta_name]["sha256"])
    mixed = root / "mixed"
    run_path(str(MIXED / "complete-camera/archive.py"))["restore"](base, delta, mixed)
    pong_archive = asset(assets, TAG, "mac-steady.tar.gz", hashes["mac-steady.tar.gz"]["sha256"])
    pong = root / "pong"
    with tarfile.open(pong_archive) as archive:
        archive.extractall(pong, filter="data")
    output = root / "recordings"
    subprocess.run([sys.executable, HERE / "rehearse.py", released, returned, receipt, previous,
                    package / "source", package / "kit", mixed, pong, output], check=True)
    subprocess.run([sys.executable, HERE / "verify_ledgers.py", output], check=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("fresh_workdir", type=Path)
    cli.add_argument("--assets", type=Path, help="Optional existing directory of pinned public game archives")
    cli.add_argument("--release", type=Path, help="An alternate release record to test on the identical cameras")
    cli.add_argument("--hosted", type=Path, help="The verified Kaggle save receipt for that alternate release")
    args = cli.parse_args()
    if (args.release is None) != (args.hosted is None):
        cli.error("--release and --hosted must be supplied together")
    root = args.fresh_workdir.resolve()
    main(root, args.assets.resolve() if args.assets else root / "downloads", args.release, args.hosted)
