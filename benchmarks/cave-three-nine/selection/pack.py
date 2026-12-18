"""Archive the untouched organizer outputs, pixel evidence and per-decision journals."""

import gzip
import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path


def digest(data):
    return sha256(data).hexdigest()


def keep(source, destination):
    data = source.read_bytes()
    name = digest(data) + source.suffix
    path = destination / name
    if not path.exists():
        path.write_bytes(data)
    assert path.read_bytes() == data
    return name


def pack(run, root, observer):
    name = run.name
    folder = root / "games" / name
    folder.mkdir(parents=True, exist_ok=True)
    assets = root / "pictures"
    assets.mkdir(exist_ok=True)
    practice = json.loads((run / "practice.json").read_bytes())
    episodes = practice.get("episodes", [practice])
    for file in ("practice.json", "gga_run_details.json", "submission.parquet"):
        shutil.copyfile(run / file, folder / file)
    images = {}
    for ep in episodes:
        evidence = run / ep["evidence_directory"]
        target = folder / ep["game"]
        target.mkdir(exist_ok=True)
        for key in ("turns", "decision-timings"):
            raw = (evidence / (key + ".jsonl")).read_bytes()
            (target / (key + ".jsonl.gz")).write_bytes(gzip.compress(raw, mtime=0))
        if ep["game"] != "cavebots":
            continue
        for pattern in (
            "cave-dig-*.png",
            "cave_build_offer-*.jpg",
            "cave_build_spend-*.jpg",
            "cave-battle-*.jpg",
        ):
            for file in sorted(evidence.glob(pattern)):
                images[file.name] = keep(file, assets)
    data = json.loads((run / "notebook/listening.json").read_bytes())
    assert all(ep["notebook_sha256"] == data["notebook_sha256"] for ep in episodes)
    manifest = {
        "ready_notebook": data["notebook_sha256"],
        "served_agent": digest((run / "notebook/agent.py").read_bytes()),
        "observer": digest(observer.read_bytes()),
        "pictures": images,
    }
    (folder / "source.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
