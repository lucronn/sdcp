"""Check where the candidate would change the selected moves on the previous ten live roads."""

from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from measure import (
    HERE,
    PREVIOUS,
    prepare,
    read,
    save,
    stock_reader,
    trace,
    unpack_archive,
)
from score import keys_at


def replay(archives, source, kit):
    past = read(PREVIOUS / "measurements.json")
    manifest = read(PREVIOUS / "archives.json")
    ids = read(HERE / "builds.json")
    result = {}
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        players = root / "players"
        prepare(players, source, kit, study=HERE)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        ordinary = stock_reader(players / "release")
        for name, group in past["qualification"]["chosen"].items():
            item = manifest[group][name]
            with TemporaryDirectory(dir=root) as tmp:
                folder = Path(tmp) / name
                unpack_archive(item, archives / item["asset"], folder)
                race = folder / (name + "-release")
                audit = read(folder / "release-audit.json")
                assert (
                    audit["book"] == ids["release"]["notebook"]
                    and audit["complete"]
                    and audit["matched"] == 599
                )
                events = trace(race, "release", ordinary)
                for event in events:
                    assert keys_at(race, event["frame"]) == event["ordinary_keys"]
                result[name] = dict(
                    seed=past["attempts"][group][name]["seed"],
                    archive=item["sha256"],
                    decisions=audit["matched"],
                    events=events,
                )
    assert result["corner2"]["events"] == read(HERE / "prior-target.json")
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("archives", "source", "kit"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = replay(args.archives.resolve(), args.source.resolve(), args.kit.resolve())
    if args.write:
        save(HERE / "history.json", result)
    elif result != read(HERE / "history.json"):
        raise ValueError("Earlier moves differ from the published replay")
    print({n: len(r["events"]) for n, r in result.items()})
