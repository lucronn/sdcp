"""Rebuild the qualification package and rescore the seven flight records and stock games."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from assess import assess, FLIGHT
from package import BUILDS, HERE, digest, prepare
from receipts import restore

sys.path.insert(0, str(FLIGHT.parent / "maze-control-clock"))
from verify import fetch, unpack


def read(path):
    return json.loads(path.read_bytes())


def verify(cache, released_assets=False):
    cache.mkdir(parents=True, exist_ok=True)
    source = fetch(
        cache,
        "delayed-flight-retry",
        "practice-source.tar.gz",
        BUILDS["released_source"],
    )
    past = read(FLIGHT / "retry-keys/qualification/archive.json")
    photos = fetch(cache, "delayed-flight-retry", past["name"], past["sha256"])
    meta = read(HERE / "archive.json")
    records = HERE / meta["name"]
    assert digest(records) == meta["sha256"] and records.stat().st_size == meta["bytes"]
    selection = read(HERE / "selection.json")
    with TemporaryDirectory(dir=cache) as temp:
        work = Path(temp)
        package = prepare(source, work)
        assert package["notebook"] == read(HERE / "package.json")["notebook"]
        masks = subprocess.check_output(
            [sys.executable, HERE / "mask_check.py", work / "from-package"]
        )
        assert json.loads(masks) == read(HERE / "masks.json")
        historic = work / "historic"
        unpack(photos, historic)
        games = work / "games"
        restore(records, historic, games)
        measured = assess(games, historic)
        assert measured == read(HERE / "results.json")
        diagnostics = subprocess.check_output(
            [
                sys.executable,
                HERE / "prompt_turns.py",
                work / "from-package",
                games,
                HERE / "results.json",
            ]
        )
        assert json.loads(diagnostics) == read(HERE / "prompt-turns.json")
        assert digest(HERE / "three-courses.mp4") == read(HERE / "film.json")["sha256"]
        assert selection["promoted"] == measured["eligible"]
        expected = BUILDS["candidate" if selection["promoted"] else "baseline"]
        assert selection["selected"] == expected
        if released_assets:
            assert selection["promoted"]
            folder = cache / "published"
            folder.mkdir(exist_ok=True)
            actual = fetch(folder, selection["tag"], "sdcp-contest.ipynb", expected)
            assert actual.read_bytes() == (work / "trial.ipynb").read_bytes()
            released = fetch(
                folder,
                selection["tag"],
                "practice-source.tar.gz",
                read(HERE / "package.json")["archive"],
            )
            with (
                tarfile.open(released) as public,
                tarfile.open(work / "practice-source.tar.gz") as rebuilt,
            ):
                assert public.getnames() == rebuilt.getnames()
                for member in public.getmembers():
                    if member.isfile():
                        assert (
                            public.extractfile(member).read()
                            == rebuilt.extractfile(member.name).read()
                        )
        print("First-life p95", measured["flights"]["pooled"])
        print(
            "October repeat",
            measured["october"]["matched"],
            "stock",
            measured["stock"]["qualifies"],
        )
        print("Selected", expected, "promoted", selection["promoted"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("--released-assets", action="store_true")
    args = cli.parse_args()
    verify(args.cache.resolve(), args.released_assets)
