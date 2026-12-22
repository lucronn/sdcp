"""Rebuild both notebooks, re-read the original pictures and verify the fresh game receipts."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from score_games import HERE, compare
from read_pictures import run

sys.path.insert(0, str(HERE.parents[1] / "maze-control-clock"))
from verify import fetch, unpack


def read(path):
    return json.loads(path.read_bytes())


def verify(cache):
    cache.mkdir(exist_ok=True, parents=True)
    pins = read(HERE / "builds.json")
    pictures = read(HERE.parent / "retry-keys/qualification/archive.json")
    tag = "delayed-flight-retry"
    src = fetch(cache, tag, "practice-source.tar.gz", pins["released_source"])
    archive = fetch(cache, tag, pictures["name"], pictures["sha256"])
    patch = HERE / "native-area.patch"
    assert sha256(patch.read_bytes()).hexdigest() == pins["patch"]
    with TemporaryDirectory(dir=cache) as temp:
        work = Path(temp)
        for role in ("baseline", "candidate"):
            root = work / role
            with tarfile.open(src) as payload:
                payload.extractall(root, filter="data")
            if role == "candidate":
                subprocess.run(["patch", "-p1", "-i", patch], cwd=root, check=True)
            notebook = work / (role + ".ipynb")
            subprocess.run(
                [sys.executable, "build_submission.py", notebook], cwd=root, check=True
            )
            assert sha256(notebook.read_bytes()).hexdigest() == pins[role]
            (cell,) = (
                c for c in read(notebook)["cells"] if c["id"] == "native-helpers"
            )
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    "".join(cell["source"]) + "\nassert all(results.values())",
                ],
                cwd=root,
                check=True,
            )
        historic = work / "historic"
        unpack(archive, historic)
        fresh = work / "fresh"
        members = {
            "gga_run_details.json",
            "practice.json",
            "pictures.json",
            "submission.parquet",
            "turns.jsonl",
        }
        with ZipFile(HERE / "game-receipts.zip") as payload:
            for role in ("B-baseline", "B-candidate"):
                dest = fresh / role
                dest.mkdir(parents=True)
                for name in members:
                    (dest / name).write_bytes(payload.read(role + "/" + name))
                (dest / "pictures").symlink_to(
                    historic / "repeat-B/pictures", target_is_directory=True
                )
        assert compare(fresh, historic / "repeat-B") == read(HERE / "games.json")
        measured = run(work / "baseline", work / "candidate", historic)
        saved = read(HERE / "reads.json")
        for field in ("courses", "full_frame_scans", "timed_frames"):
            assert measured[field] == saved[field], field
        for role, blocks in saved["times_ns"].items():
            assert len(blocks) == 6 and all(len(block) == 50 for block in blocks)
            samples = sorted(v for block in blocks for v in block)
            expected = {
                name: samples[ceil(len(samples) * q) - 1] / 1e6
                for name, q in (("median_ms", 0.5), ("p95_ms", 0.95))
            }
            assert expected == saved["summary"][role]
        before, after = (
            saved["summary"][r]["p95_ms"] for r in ("baseline", "candidate")
        )
        gain = 1 - after / before
        identical = all(not c["differences"] for c in saved["courses"].values())
        assert saved["p95_reduction"] == gain
        assert saved["pictured_read_gate"] == (identical and gain >= 0.10)
        print("Original game receipts and measured percentiles verified.")
        print("Local picture-read timing (ms):", measured["summary"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    verify(cli.parse_args().cache.resolve())
