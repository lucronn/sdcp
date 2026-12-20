"""Keep native practice output, original frame clocks and the photographs used for joining."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile
import argparse


def pack(run, script, output):
    data = json.loads((run / "practice.json").read_bytes())
    files = {"practice.json", "gga_run_details.json", "submission.parquet", "notebook/listening.json",
             "notebook/server.log"}
    frames = sorted(str(p.relative_to(run)) for p in (run / "render-timings").rglob("*.jsonl.gz"))
    files.update(frames)
    if (run / "notebook/agent-timings.bin").is_file():
        files.add("notebook/agent-timings.bin")
    for episode in data.get("episodes", [data]):
        base = run / episode["evidence_directory"]
        for name in ("practice.json", "turns.jsonl", "decision-timings.jsonl", "best.json", "best.jpg"):
            p = base / name
            if p.is_file():
                files.add(str(p.relative_to(run)))
        first = next(iter(sorted((base / "opening").glob("*.jpg"))))
        files.add(str(first.relative_to(run)))
    agent = sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
    assert agent == data["source_sha256"]
    info = dict(runner=sha256(script.read_bytes()).hexdigest(), agent=agent, render_files=frames)
    with tarfile.open(output, "x:xz", preset=2) as archive:
        def add(name, value):
            member = tarfile.TarInfo(name)
            member.size = len(value)
            archive.addfile(member, BytesIO(value))
        add("capture.json", json.dumps(info, sort_keys=True).encode())
        for name in sorted(files):
            add(name, (run / name).read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "script", "output"):
        parser.add_argument(name, type=Path)
    pack(**vars(parser.parse_args()))
