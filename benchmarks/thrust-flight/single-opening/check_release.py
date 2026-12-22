"""Rebuild both pilots and reproduce the measurements from the public game records."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from measure import HERE, PINS, compare, read
from targets import targets
from full_games import recording

BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "maze-control-clock"))
from verify import fetch, unpack

TAG = "single-opening-flight"
BASE = "serial-cave-mining"


def download(cache, tag, name, pin):
    folder = cache / tag
    folder.mkdir(parents=True, exist_ok=True)
    return fetch(folder, tag, name, pin)


def game_files(cache, meta, tag, target):
    archive = download(cache, tag, meta["name"], meta["sha256"])
    assert archive.stat().st_size == meta["bytes"]
    unpack(archive, target)


def verify(cache):
    cache.mkdir(parents=True, exist_ok=True)
    state = read(HERE / "selection.json")
    evidence = read(HERE / "results.json")
    package = download(cache, BASE, "practice-source.tar.gz", PINS["source"])
    baseline = download(cache, BASE, "sdcp-contest.ipynb", PINS["released"])
    candidate = download(cache, TAG, state["trial_asset"], PINS["trial"])
    with TemporaryDirectory(dir=cache) as work:
        root = Path(work)
        sources = {}
        for role, book in (("released", baseline), ("trial", candidate)):
            source = root / role
            sources[role] = source
            with tarfile.open(package) as bundle:
                bundle.extractall(source, filter="data")
            if role == "trial":
                subprocess.run(
                    ["patch", "-p1", "-i", HERE / "field-center.patch"],
                    cwd=source,
                    check=True,
                )
            rebuilt = root / (role + ".ipynb")
            subprocess.run(
                [sys.executable, "build_submission.py", rebuilt], cwd=source, check=True
            )
            assert rebuilt.read_bytes() == book.read_bytes()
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
            cwd=sources["trial"],
            env={**os.environ, "PYTHONPATH": str(sources["trial"])},
            check=True,
        )
        games, first = root / "games", root / "previous-flights"
        game_files(
            cache, read(HERE.parent / "archive.json"), "thrust-flight-evidence", first
        )
        game_files(cache, read(HERE / "archive.json"), TAG, games)
        for role, receipt in read(HERE / "recordings.json").items():
            movie = download(cache, TAG, receipt["name"], receipt["sha256"])
            assert recording(games / ("B-" + role), movie, check_only=True) == receipt
        result = json.loads(
            json.dumps(compare(games, first, list(evidence["courses"])))
        )
        assert result == evidence
        assert targets(games, sources["released"], sources["trial"]) == read(
            HERE / "targets.json"
        )
        assert list(result["courses"]) == ["B"] and not result["courses"]["B"]["passed"]
        assert not state["promoted"] and not result["qualifies_for_packaging"]
        assert (
            state["selected"] == state["previous"] == PINS["released"]
            and state["candidate"] == PINS["trial"]
        )
        print(
            json.dumps(
                dict(
                    courses={
                        k: [v["released"]["gates"], v["trial"]["gates"]]
                        for k, v in result["courses"].items()
                    },
                    historical_october=result["historical_october"],
                    selected=state["selected"],
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    verify(cli.parse_args().cache.resolve())
