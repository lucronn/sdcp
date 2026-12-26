"""Run the frozen trial for four minutes and re-audit the original selected game on this host."""
from argparse import ArgumentParser
import gzip
from hashlib import file_digest
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
QUAL = BENCH / "maze-flower-approach/shared-arrow/pictured-landings/qualification"
sys.path.insert(0, str(QUAL))
from native import TEN_MINUTES, read, save


def restore_selected(root):
    previous = read(HERE.parent / "repeated-walk/archives.json")
    sources = previous["pairs"]["ubuntu-nov20"]
    selected = root / "games/parent"
    selected.mkdir(parents=True)
    for source in ("parent-decisions.zst", "practice-records.tar.gz"):
        name = sources[source]
        pin = previous["files"][name]
        subprocess.run(["gh", "release", "download", pin["release"], "--repo", "lucronn/sdcp",
                        "--pattern", name, "--dir", root], check=True)
        raw = root / name
        with raw.open("rb") as data:
            if raw.stat().st_size != pin["bytes"] or file_digest(data, "sha256").hexdigest() != pin["sha256"]:
                raise ValueError(f"Unexpected original archive {name}")
        if source.endswith(".zst"):
            raw.rename(selected / "decisions.zst")
        else:
            with tarfile.open(raw) as archive:
                members = [m for m in archive.getmembers() if m.name.startswith("parent/")]
                archive.extractall(root / "games", members=members, filter="data")
    (root / "original-audit.json").write_bytes((selected / "audit.json").read_bytes())
    with gzip.open(selected / "turns.jsonl.gz", "rb") as src, (selected / "turns.jsonl").open("wb") as dest:
        shutil.copyfileobj(src, dest)


def primary(root, study=HERE / "study.json"):
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    save(evidence / "environment.json", dict(system=platform.platform(), machine=platform.machine(),
         python=platform.python_version(), run_id=os.environ.get("GITHUB_RUN_ID"), commit=os.environ.get("GITHUB_SHA")))
    restore_selected(root)
    steps = {}
    for role, operations in (("parent", ("stage", "audit")), ("trial", ("stage", "play", "audit"))):
        steps[role] = {}
        for op in operations:
            with (evidence / f"{role}-{op}.log").open("wb") as log:
                run = subprocess.run([sys.executable, QUAL / "native.py", op, root, "diagnostic", role,
                                      "--study", study], stdout=log, stderr=subprocess.STDOUT)
            steps[role][op] = run.returncode
            save(evidence / "operations.json", steps)
            run.check_returncode()
    if read(root / "records/parent/audit.json") != read(root / "original-audit.json"):
        raise ValueError("Selected game did not reproduce its original audit")
    sys.path.insert(0, str(TEN_MINUTES))
    from pack import pack
    pack(root / "games", root / "records", evidence / "pair")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--study", type=Path, default=HERE / "study.json")
    args = cli.parse_args()
    primary(args.root.resolve(), args.study.resolve())
