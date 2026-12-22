"""Verify course pairs, unchanged stock games and the selected contest notebook from public artifacts."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from courses import HERE, PINS, courses, read
from package_checks import replay, stock

sys.path.insert(0, str(HERE.parents[1] / "single-opening"))
from full_games import recording

sys.path.insert(0, str(HERE.parents[2] / "maze-control-clock"))
from verify import fetch, unpack

TAG = "delayed-flight-retry"


def verify(cache):
    def download(tag, name, digest):
        loc = cache / tag
        loc.mkdir(parents=True, exist_ok=True)
        return fetch(loc, tag, name, digest)

    cache.mkdir(parents=True, exist_ok=True)
    state = read(HERE / "selection.json")
    with TemporaryDirectory(dir=cache) as td:
        work = Path(td)
        parent = download(
            "serial-cave-mining", "practice-source.tar.gz", PINS["source"]
        )
        candidate = download(
            "flight-retry-keys", PINS["choice"] + "-retry.ipynb", PINS["trial"]
        )
        patched = work / "source"
        with tarfile.open(parent) as src:
            src.extractall(patched, filter="data")
        for patch in (
            HERE.parents[1] / "pictured-retry/pictured-retry.patch",
            HERE.parent / (PINS["choice"] + ".patch"),
        ):
            subprocess.run(["patch", "-p1", "-i", patch], cwd=patched, check=True)
        rebuilt = work / "candidate.ipynb"
        subprocess.run(
            [sys.executable, "build_submission.py", rebuilt], cwd=patched, check=True
        )
        assert rebuilt.read_bytes() == candidate.read_bytes()
        locations = {}
        for tag, receipt in (
            (TAG, read(HERE / "archive.json")),
            ("flight-retry-keys", read(HERE.parent / "archive.json")),
            (
                "pictured-flight-retry",
                read(HERE.parents[1] / "pictured-retry/archive.json"),
            ),
        ):
            dest = work / tag
            locations[tag] = dest
            archive = download(tag, receipt["name"], receipt["sha256"])
            assert archive.stat().st_size == receipt["bytes"]
            unpack(archive, dest)
        games = locations[TAG]
        (games / "B-trial").symlink_to(
            locations["flight-retry-keys"] / ("B-" + PINS["choice"])
        )
        (games / "B-released").symlink_to(
            locations["pictured-flight-retry"] / "B-released"
        )
        result = json.loads(json.dumps(courses(games)))
        assert result == read(HERE / "results.json")
        for folder, receipt in read(HERE / "recordings.json").items():
            movie = download(receipt["tag"], receipt["name"], receipt["sha256"])
            assert recording(games / folder, movie, check_only=True) == {
                k: v for k, v in receipt.items() if k != "tag"
            }
        assert state["course_checks"] == result["qualifies_for_packaging"]
        qualifies = False
        if state["course_checks"]:
            repeat, roster = replay(games), stock()
            assert repeat == read(HERE / "repeat.json") and roster == read(
                HERE / "stock.json"
            )
            assert (
                state["packaged_repeat"] == repeat["qualifies"]
                and state["stock"] == roster["qualifies"]
            )
            qualifies = repeat["qualifies"] and roster["qualifies"]
        assert state["promoted"] == qualifies
        assert (
            state["previous"] == PINS["released"]
            and state["candidate"] == PINS["trial"]
        )
        assert state["selected"] == PINS["trial" if qualifies else "released"]
        if qualifies:
            source = download(TAG, state["source_asset"], state["source_sha256"])
            package = work / "package"
            with tarfile.open(source) as tar:
                tar.extractall(package, filter="data")
            for name in ("agent.py", "thrust_flight.py", "tests/test_thrust_flight.py"):
                assert (package / name).read_bytes() == (patched / name).read_bytes()
            built = work / "package.ipynb"
            subprocess.run(
                [sys.executable, "build_submission.py", built], cwd=package, check=True
            )
            assert (
                built.read_bytes()
                == candidate.read_bytes()
                == download(
                    TAG, state["notebook_asset"], state["selected"]
                ).read_bytes()
            )
        print("Selected", state["selected"], "promoted", state["promoted"], flush=True)
        print(
            {
                case: row["trial"]["attempts_with_crossings"]
                for case, row in result["courses"].items()
            },
            flush=True,
        )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    verify(cli.parse_args().cache.resolve())
