"""Download and re-score the native browser timing records from the public release."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from details import details
from run import BENCH, HERE, PINS, read, study
from archive import HOSTS

sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from prepare import stage


def file_hash(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def restore(root, stage_path=None):
    manifest = read(HERE / "archives.json")
    root.mkdir(parents=True, exist_ok=True)
    if stage_path is None:
        stage_path = root / "stage"
        if not stage_path.exists():
            stage(stage_path, notebook_release=PINS)
    if file_hash(stage_path/"sdcp-contest.ipynb") != PINS["notebook"]:
        raise ValueError("Expected the selected stock notebook")
    item = manifest["combined"]
    archive = root / item["name"]
    if not archive.exists():
        with TemporaryDirectory(dir=root) as tmp:
            pending = Path(tmp) / item["name"]
            request = Request(item["url"], headers={"User-Agent":"SDCP-practice-verify"})
            with urlopen(request, timeout=120) as source, pending.open("wb") as target:
                shutil.copyfileobj(source, target)
            if file_hash(pending) != item["sha256"]:
                raise ValueError("Downloaded original recording differs")
            pending.replace(archive)
    if archive.stat().st_size != item["bytes"] or file_hash(archive) != item["sha256"]:
        raise ValueError("Unexpected combined native archive")
    with TemporaryDirectory(dir=root) as tmp:
        subprocess.run(["tar", "--zstd", "-xf", archive, "-C", tmp], check=True)
        for arch in HOSTS:
            raw = Path(tmp)/arch
            native = study(stage_path, raw, verify=True)
            if native != read(HERE / f"{arch}.json") or details(raw) != read(HERE / f"{arch}-details.json"):
                raise ValueError(f"Published timings or camera comparisons differ for {arch}")
            print(arch, "original clocks, controls and delivered pictures verified", flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("--stage",type=Path,help="Reuse an existing staged stock notebook and source")
    args = cli.parse_args()
    restore(args.root.resolve(), args.stage.resolve() if args.stage else None)
