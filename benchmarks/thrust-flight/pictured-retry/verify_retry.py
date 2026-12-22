"""Rebuild the public trial and reproduce its selection from the original organizer evidence."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from measure_retry import HERE, PINS, analyze, read

sys.path.insert(0, str(HERE.parent / "single-opening"))
from full_games import recording

sys.path.insert(0, str(HERE.parents[1] / "maze-control-clock"))
from verify import fetch, unpack

TAG = "pictured-flight-retry"
PREVIOUS = "serial-cave-mining"


def verify(cache):
    state, recorded = read(HERE / "selection.json"), read(HERE / "results.json")
    cache.mkdir(parents=True, exist_ok=True)

    def download(tag, name, digest):
        dest = cache / tag
        dest.mkdir(exist_ok=True)
        return fetch(dest, tag, name, digest)

    with TemporaryDirectory(dir=cache) as td:
        temp = Path(td)
        original = download(PREVIOUS, "practice-source.tar.gz", PINS["source"])
        for role, tag, name in (
            ("released", PREVIOUS, "sdcp-contest.ipynb"),
            ("trial", TAG, state["notebook_asset"]),
        ):
            src = temp / role
            with tarfile.open(original) as tar:
                tar.extractall(src, filter="data")
            if role == "trial":
                subprocess.run(
                    ["patch", "-p1", "-i", HERE / "pictured-retry.patch"],
                    cwd=src,
                    check=True,
                )
            rebuild = temp / (role + ".ipynb")
            subprocess.run(
                [sys.executable, "build_submission.py", rebuild], cwd=src, check=True
            )
            assert rebuild.read_bytes() == download(tag, name, PINS[role]).read_bytes()
        trial = temp / "trial"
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
            cwd=trial,
            check=True,
            env={**os.environ, "PYTHONPATH": str(trial)},
        )
        games, older = temp / "games", temp / "earlier"
        for tag, info, folder in (
            (TAG, read(HERE / "archive.json"), games),
            (
                "single-opening-flight",
                read(HERE.parent / "single-opening/archive.json"),
                older,
            ),
        ):
            archive = download(tag, info["name"], info["sha256"])
            assert archive.stat().st_size == info["bytes"]
            unpack(archive, folder)
        for role, receipt in read(HERE / "recordings.json").items():
            video = download(receipt["tag"], receipt["name"], receipt["sha256"])
            measured = recording(games / ("B-" + role), video, check_only=True)
            assert measured == {k: v for k, v in receipt.items() if k != "tag"}
        rebuilt = json.loads(
            json.dumps(analyze(games, older, list(recorded["courses"])))
        )
        assert rebuilt == recorded
        assert state["course_checks"] == rebuilt["qualifies_for_packaging"]
        assert (
            list(rebuilt["courses"]) == ["B"] and not rebuilt["courses"]["B"]["passed"]
        )
        assert not state["course_checks"] and not state["promoted"]
        assert (
            state["candidate"] == PINS["trial"]
            and state["selected"] == state["previous"] == PINS["released"]
        )
        print(
            json.dumps(
                {
                    case: {
                        "gates_by_attempt": row["trial"]["attempts_with_crossings"],
                        "retry_sessions": row["sessions"],
                        "passed": row["passed"],
                    }
                    for case, row in rebuilt["courses"].items()
                },
                indent=2,
            )
        )
        print("Selected notebook:", state["selected"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    verify(cli.parse_args().cache.resolve())
