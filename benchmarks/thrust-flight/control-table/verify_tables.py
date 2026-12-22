"""Rebuild the published notebook and verify the table flights and the prose/stock controls."""

from argparse import ArgumentParser
from hashlib import file_digest
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from score_tables import HERE, FLIGHT, PINS, NAMES, read, score

sys.path.insert(0, str(FLIGHT / "pillar-reader"))
from records import restore_flights

sys.path.append(str(FLIGHT.parent))
fetch = import_module("maze-control-clock.verify").fetch

TAG = "flight-control-tables"
PARENT = "visible-gate-approach"


def digest(path):
    with path.open("rb") as body:
        return file_digest(body, "sha256").hexdigest()


def rebuilt(source, dest, expected):
    subprocess.run(
        [sys.executable, "build_submission.py", dest], cwd=source, check=True
    )
    assert dest.read_bytes() == expected.read_bytes()


def verify(cache):
    cache.mkdir(exist_ok=True, parents=True)
    old = cache / "previous"
    old.mkdir(exist_ok=True)
    base = fetch(old, PARENT, "practice-source.tar.gz", PINS["source"])
    baseline = fetch(old, PARENT, "sdcp-contest.ipynb", PINS["released"])
    previous = read(FLIGHT / "gate-approach/archive.json")
    history = fetch(old, PARENT, previous["name"], previous["sha256"])
    archive = read(HERE / "archive.json")
    data = fetch(cache, TAG, archive["name"], archive["sha256"])
    selection = read(HERE / "selection.json")
    trial = fetch(cache, TAG, selection["trial_notebook"], PINS["trial"])
    package = fetch(cache, TAG, selection["trial_source"], PINS["trial_source"])
    patch = HERE / "flight-key-table.patch"
    assert digest(patch) == PINS["patch"]
    with TemporaryDirectory(dir=cache) as temp:
        work = Path(temp)
        src = work / "source"
        src.mkdir()
        with tarfile.open(base) as a:
            a.extractall(src, filter="data")
        rebuilt(src, work / "old.ipynb", baseline)
        subprocess.run(["patch", "-p1", "-i", patch], cwd=src, check=True)
        rebuilt(src, work / "new.ipynb", trial)
        with tarfile.open(base) as before, tarfile.open(package) as after:
            assert before.getnames() == after.getnames()
            changed = []
            for member in after.getmembers():
                if member.isfile():
                    content = after.extractfile(member).read()
                    assert content == (src / member.name).read_bytes()
                    if before.extractfile(member.name).read() != content:
                        changed.append(member.name)
            assert sorted(changed) == sorted(PINS["changed"])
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
            cwd=src,
            check=True,
        )
        previous_dir = work / "previous"
        restore_flights(history, previous_dir, names=("B-trial",))
        games = work / "games"
        restore_flights(data, games, names=NAMES)
        measured = score(games, previous_dir)
        assert json.loads(json.dumps(measured)) == read(HERE / "results.json")
        assert measured["eligible"] == selection["promoted"]
        assert (
            selection["selected"]
            == PINS["trial" if measured["eligible"] else "released"]
        )
        assert (
            digest(HERE / "flying-from-the-manual.mp4")
            == read(HERE / "film.json")["sha256"]
        )
        for case, row in measured["courses"].items():
            print(
                case,
                "first-flight gates",
                row["released"]["first_life_gates"],
                "to",
                row["trial"]["first_life_gates"],
                "first accepted table inputs",
                row["trial"]["inputs"]["first"],
            )
        print(
            "Prose repeat",
            measured["prose_repeat"]["matches"],
            "stock games",
            len(measured["stock"]),
            "selected",
            selection["selected"],
        )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=lambda v: Path(v).resolve())
    verify(cli.parse_args().cache)
