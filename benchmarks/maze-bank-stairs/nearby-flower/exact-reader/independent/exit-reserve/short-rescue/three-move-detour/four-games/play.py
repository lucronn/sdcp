"""Run and pack one registered four-game circuit using the established organizer harness."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
QUAL = HERE.parents[6] / "qualification"
PACKER = HERE.parents[7] / "unfamiliar-paddle/pack.py"


def play(host, mode, project, kit, book, work):
    identity = json.loads((HERE.parent / "identity.json").read_bytes())
    build = json.loads((work / f"{host}-checks.json").read_bytes())
    assert build["host"] == host and build["builder_matches"]
    assert build["candidate"] == identity["candidate"] == sha256(book.read_bytes()).hexdigest()
    harness = (project / "runs/maze-bank-stairs-20261220/nearby-flower/exact-reader/built/candidate-project"
               if host == "linux" else project)
    folder = work / host
    folder.mkdir(exist_ok=True)
    if mode == "profiled":
        previous = json.loads((folder / "records/ordinary.job.json").read_bytes())
        assert (previous["notebook"], previous["host"], previous["slot"]) == (identity["candidate"], host, "ordinary")
    runner = run_path(str(QUAL / "run.py"))["run_job"]
    runner(harness, kit, folder, host, mode, "candidate", {"candidate": book},
           profiled=mode == "profiled", expected_notebook=identity["candidate"])
    run_path(str(QUAL / "collect.py"))["collect"](folder, folder / "records", PACKER, [mode])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=("mac", "linux"))
    parser.add_argument("mode", choices=("ordinary", "profiled"))
    for name in ("project", "kit", "book", "work"):
        parser.add_argument(name, type=lambda text: Path(text).resolve())
    play(**vars(parser.parse_args()))
