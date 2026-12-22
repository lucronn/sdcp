"""Rebuild both readers and check their positions and course results from the original frames."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from audit import HERE, archive
from records import restore_flights
from score import PINS, score

FLIGHT = HERE.parent
sys.path.insert(0, str(FLIGHT / "retry-read-time/qualification"))
from receipts import restore

# This script is also named verify.py. Load the data-transfer helpers by path.
from importlib.util import module_from_spec, spec_from_file_location

spec = spec_from_file_location(
    "maze_evidence_io", FLIGHT.parent / "maze-control-clock/verify.py"
)
evidence_io = module_from_spec(spec)
spec.loader.exec_module(evidence_io)


def read(path):
    return json.loads(path.read_bytes())


def verify(cache):
    cache.mkdir(exist_ok=True, parents=True)
    trial_asset = evidence_io.fetch(
        cache, "pictured-pillar-reader", "pillar-reader-trial.ipynb", PINS["trial"]
    )
    source = evidence_io.fetch(
        cache, "full-frame-flight-reader", "practice-source.tar.gz", PINS["source"]
    )
    old = read(FLIGHT / "retry-keys/qualification/archive.json")
    old_files = evidence_io.fetch(
        cache, "delayed-flight-retry", old["name"], old["sha256"]
    )
    recent = FLIGHT / "retry-read-time/qualification"
    receipts = read(recent / "archive.json")
    receipt_file = recent / receipts["name"]
    assert sha256(receipt_file.read_bytes()).hexdigest() == receipts["sha256"]
    recording = read(HERE / "archive.json")
    fresh_files = evidence_io.fetch(
        cache, "pictured-pillar-reader", recording["name"], recording["sha256"]
    )
    patch = HERE / "paired-pillars.patch"
    assert sha256(patch.read_bytes()).hexdigest() == PINS["patch"]
    with TemporaryDirectory(dir=cache) as temp:
        work = Path(temp)
        sources = {}
        for role in ("released", "trial"):
            checkout = work / role
            checkout.mkdir()
            with tarfile.open(source) as tar:
                tar.extractall(checkout, filter="data")
            if role == "trial":
                subprocess.run(["patch", "-p1", "-i", patch], cwd=checkout, check=True)
            book = work / (role + ".ipynb")
            subprocess.run(
                [sys.executable, "build_submission.py", book], cwd=checkout, check=True
            )
            assert sha256(book.read_bytes()).hexdigest() == PINS[role]
            if role == "trial":
                assert book.read_bytes() == trial_asset.read_bytes()
            (native,) = [c for c in read(book)["cells"] if c["id"] == "native-helpers"]
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    "".join(native["source"]) + "\nassert all(results.values())",
                ],
                cwd=checkout,
                check=True,
            )
            sources[role] = checkout
        old_games, previous, games = (
            work / d for d in ("old-games", "previous-release", "fresh")
        )
        evidence_io.unpack(old_files.resolve(), old_games)
        restore(receipt_file, old_games, previous)
        restore_flights(fresh_files, games)
        measurements = archive(previous, sources)
        assert measurements == read(HERE / "archived-readings.json")
        result = score(games, previous, sources, measurements)
        assert json.loads(json.dumps(result)) == read(HERE / "results.json")
        film = read(HERE / "film.json")
        assert (
            sha256((HERE / "tracking-the-plane.mp4").read_bytes()).hexdigest()
            == film["sha256"]
        )
        print("Archived readings", measurements["totals"])
        for c, row in result["cases"].items():
            print(
                c,
                [
                    (k, v["first_life_gates"], v["first_crash_frame"], v["replies"])
                    for k, v in row["sides"].items()
                ],
            )
        print("Qualifies for wider tests:", result["eligible_for_qualification"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=lambda p: Path(p).resolve())
    verify(cli.parse_args().cache)
