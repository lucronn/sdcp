"""Reproduce the matched held-key study using only the public notebooks, recordings and receipts."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from key_check import HERE, PINS, analyze, read

sys.path.insert(0, str(HERE.parent / "single-opening"))
from full_games import recording

sys.path.insert(0, str(HERE.parents[1] / "maze-control-clock"))
from verify import fetch, unpack

TAG = "flight-retry-keys"


def verify(cache):
    def download(tag, name, digest):
        path = cache / tag
        path.mkdir(parents=True, exist_ok=True)
        return fetch(path, tag, name, digest)

    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cache) as work:
        root = Path(work)
        original = download(
            "serial-cave-mining", "practice-source.tar.gz", PINS["source"]
        )
        texts = []
        for role in ("held", "neutral"):
            folder = root / role
            with tarfile.open(original) as archive:
                archive.extractall(folder, filter="data")
            subprocess.run(
                [
                    "patch",
                    "-p1",
                    "-i",
                    HERE.parent / "pictured-retry/pictured-retry.patch",
                ],
                cwd=folder,
                check=True,
            )
            first = root / (role + "-parent.ipynb")
            subprocess.run(
                [sys.executable, "build_submission.py", first], cwd=folder, check=True
            )
            assert (
                first.read_bytes()
                == download(
                    "pictured-flight-retry",
                    "pictured-retry-trial.ipynb",
                    PINS["parent_trial"],
                ).read_bytes()
            )
            subprocess.run(
                ["patch", "-p1", "-i", HERE / (role + ".patch")], cwd=folder, check=True
            )
            candidate = root / (role + ".ipynb")
            subprocess.run(
                [sys.executable, "build_submission.py", candidate],
                cwd=folder,
                check=True,
            )
            assert (
                candidate.read_bytes()
                == download(TAG, role + "-retry.ipynb", PINS[role]).read_bytes()
            )
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "unittest",
                    "discover",
                    "-s",
                    "tests",
                    "-p",
                    "test_thrust_flight.py",
                ],
                cwd=folder,
                env={**os.environ, "PYTHONPATH": str(folder)},
                check=True,
            )
            texts.append((folder / "thrust_flight.py").read_text())
        assert (
            texts[0].count("*, neutral_retry=False") == 1
            and texts[0].replace("*, neutral_retry=False", "*, neutral_retry=True")
            == texts[1]
        )
        previous, games = root / "previous", root / "games"
        for tag, meta, dest in (
            (TAG, read(HERE / "archive.json"), games),
            (
                "pictured-flight-retry",
                read(HERE.parent / "pictured-retry/archive.json"),
                previous,
            ),
        ):
            data = download(tag, meta["name"], meta["sha256"])
            assert data.stat().st_size == meta["bytes"]
            unpack(data, dest)
        for role, receipt in read(HERE / "recordings.json").items():
            movie = download(receipt["tag"], receipt["name"], receipt["sha256"])
            assert recording(games / ("B-" + role), movie, check_only=True) == {
                k: v for k, v in receipt.items() if k != "tag"
            }
        report = json.loads(json.dumps(analyze(games, previous)))
        assert report == read(HERE / "results.json")
        print(
            json.dumps(
                dict(
                    registered_pair=report["registered_pair"],
                    nominees=report["nominees"],
                    photographed_gates={
                        role: row["score"]["attempts_with_crossings"]
                        for role, row in report["courses"].items()
                    },
                    selected=report["selected"],
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    verify(cli.parse_args().cache.resolve())
