"""Check the notebook bytes, motion calibration, four live games, film and release decision."""

from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from rebuild import HERE, PINS, prepare, digest
from compare_approach import score
from motion import calibrate

sys.path.insert(0, str(HERE.parent / "pillar-reader"))
from records import restore_flights

sys.path.insert(0, str(HERE.parent.parent / "maze-control-clock"))
from verify import fetch


def read(path):
    return json.loads(path.read_bytes())


def verify(cache):
    cache.mkdir(exist_ok=True, parents=True)
    previous = read(HERE.parent / "pillar-reader/archive.json")
    before = fetch(
        cache, "pictured-pillar-reader", previous["name"], previous["sha256"]
    )
    current = read(HERE / "archive.json")
    after = fetch(cache, "visible-gate-approach", current["name"], current["sha256"])
    source = fetch(
        cache, "full-frame-flight-reader", "practice-source.tar.gz", PINS["source"]
    )
    asset = fetch(
        cache, "visible-gate-approach", "gate-approach-trial.ipynb", PINS["trial"]
    )
    with TemporaryDirectory(dir=cache) as td:
        work = Path(td)
        sources = prepare(source, work, asset)
        old, new = work / "old", work / "new"
        restore_flights(before, old)
        restore_flights(after, new)
        assert calibrate(old) == read(HERE / "motion.json")
        measured = score(new, old, sources)
        assert json.loads(json.dumps(measured)) == read(HERE / "results.json")
        assert (
            digest(HERE / "flying-the-approach.mp4")
            == read(HERE / "film.json")["sha256"]
        )
        for case, row in measured["cases"].items():
            print(
                case,
                [
                    (
                        role,
                        s["first_life_gates"],
                        s["first_crash_frame"],
                        s["replies"],
                        s["p95_ms"],
                    )
                    for role, s in row["sides"].items()
                ],
            )
        print("Qualifies for wider games:", measured["qualifies_for_wider_games"])
        if measured["qualifies_for_wider_games"]:
            from qualification_check import verify_wider

            verify_wider(fetch, cache, work, new, sources)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=lambda v: Path(v).resolve())
    verify(cli.parse_args().cache)
