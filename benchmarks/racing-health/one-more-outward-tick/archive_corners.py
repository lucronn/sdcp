"""Check the fixed sixteen-road refill archive for a second independent corner to test live."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "two-crashes-on-606925"))
from other_roads import scan
from original import digest, read, unpack_archive


def exposures(archives, selected, kit):
    sys.path[:0] = [str(selected), str(kit)]
    import agent

    if digest(Path(agent.__file__)) != read(HERE / "release.json")["agent"]:
        raise ValueError("Different selected participant")
    previous = HERE.parent / "paired-refill-route"
    manifest = read(previous / "archives.json")["groups"]["roads"]
    seeds = read(previous / "courses.json")["unseen"]
    rows = {}
    for road, seed in seeds.items():
        entry = manifest[road]
        with TemporaryDirectory() as temp:
            folder = Path(temp) / road
            unpack_archive(entry, archives / entry["asset"], folder)
            if not read(folder / "release-audit.json")["complete"]:
                raise ValueError("The archived control had an incomplete clock")
            race = folder / (road + "-release")
            if read(race / "practice.json")["practice_racing_layout"]["seed"] != seed:
                raise ValueError("Unexpected road")
            row = scan(race, agent)
            rows[road] = dict(seed=seed, archive=entry["sha256"], **row)
    return rows


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("archives", "selected", "kit"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(
        json.dumps(
            exposures(
                args.archives.resolve(), args.selected.resolve(), args.kit.resolve()
            ),
            indent=2,
        )
    )
