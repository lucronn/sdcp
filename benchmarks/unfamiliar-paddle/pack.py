"""Retain the game pictures, served notebook identity, replies and organizer receipts."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile


def pack(run, output):
    practice = json.loads((run / "practice.json").read_bytes())
    identity = json.loads((run / "notebook/listening.json").read_bytes())[
        "notebook_sha256"
    ]
    assert identity == practice["notebook_sha256"]
    source = sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
    assert source == practice["source_sha256"]
    module = run / "notebook/paddle.py"
    served = dict(
        notebook=identity,
        agent=source,
        paddle=sha256(module.read_bytes()).hexdigest() if module.exists() else None,
    )
    trail = run / "notebook/growing_trail.py"
    if trail.exists():
        served["growing_trail"] = sha256(trail.read_bytes()).hexdigest()
    blocks = run / "notebook/falling_blocks.py"
    if blocks.exists():
        served["falling_blocks"] = sha256(blocks.read_bytes()).hexdigest()
    files = ["practice.json", "gga_run_details.json", "submission.parquet"]
    if (run / "pictures.json").is_file():
        files += ["pictures.json", "turns.jsonl"]
        files += [str(p.relative_to(run)) for p in (run / "pictures").glob("*.jpg")]
    elif "game_order" in practice:
        # Each selected score picture is saved beside its ledger. The opening
        # directory is duplicated in the per-turn hashes and is much larger.
        for game in practice["game_order"]:
            folder = run / "games" / game
            files += [
                str(p.relative_to(run))
                for p in folder.iterdir()
                if p.is_file()
                and (p.suffix in {".json", ".jpg"} or p.name == "turns.jsonl")
            ]
    else:
        files += [
            p.name
            for p in run.iterdir()
            if p.is_file()
            and p.name not in files
            and (p.suffix in {".json", ".jpg"} or p.name == "turns.jsonl")
        ]
    with tarfile.open(output, "x:xz", preset=2) as archive:

        def add(name, data):
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, BytesIO(data))

        add("served.json", json.dumps(served, sort_keys=True).encode())
        for name in sorted(files):
            add(name, (run / name).read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    pack(args.run, args.archive)
