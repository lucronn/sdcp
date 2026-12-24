"""Compare the three new live trial recordings with their previously recorded full finishes."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from refill_results import HERE, LAST, read, save
from road_results import steering, unpack_archive


def entry(study, name):
    selected = read(study / "measurements.json")["qualification"]["chosen"][name]
    return read(study / "archives.json")[selected][name]


def compare(current, previous):
    result = {}
    for name, role in (
        ("corner2", "trial"),
        ("width06", "release"),
        ("extraTick3", "release"),
    ):
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            old = entry(LAST, name)
            new = entry(HERE, name)
            unpack_archive(old, previous / old["asset"], tmp / "old")
            unpack_archive(new, current / new["asset"], tmp / "new")
            result[name] = dict(
                previous=old["sha256"],
                current=new["sha256"],
                previous_role=role,
                comparison=steering(
                    tmp / "old" / (name + "-" + role), tmp / "new" / (name + "-trial")
                ),
            )
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("current", type=Path)
    cli.add_argument("previous", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = compare(args.current.resolve(), args.previous.resolve())
    if args.write:
        save(HERE / "matched-finishes.json", result)
    elif result != read(HERE / "matched-finishes.json"):
        raise ValueError("The original cameras or controls differ")
    print(
        {
            n: [
                r["comparison"]["differing_requests"],
                r["comparison"]["differing_pictures"],
            ]
            for n, r in result.items()
        }
    )
