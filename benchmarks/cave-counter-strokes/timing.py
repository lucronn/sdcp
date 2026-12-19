"""Time repeated decoder passes across exactly the same distinct archived counter masks."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
from time import thread_time_ns
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image


def pack(path):
    from observer import archive_fields

    with ZipFile(path, "x", ZIP_DEFLATED) as output:
        for key, mask, _ in archive_fields():
            output.writestr(key, mask.tobytes())


def measure(archive, old_path, new_path, ids):
    masks = []
    with ZipFile(archive) as bank:
        for name in sorted(bank.namelist()):
            raw = bank.read(name)
            assert len(raw) == 80 * 28 and sha256(raw).hexdigest() == name
            masks.append(Image.frombytes("L", (80, 28), raw))
    assert len(masks) == 191
    paths = {"previous": old_path, "revised": new_path}
    assert sha256(old_path.read_bytes()).hexdigest() == ids["practice_reader"]
    assert sha256(new_path.read_bytes()).hexdigest() == ids["trial_observer"]
    readers = {key: run_path(str(path))["cave_number"] for key, path in paths.items()}

    def sweep(reader):
        start = thread_time_ns()
        for mask in masks:
            reader(mask, 0)
        return thread_time_ns() - start

    for reader in readers.values():
        sweep(reader)
    times = {key: [] for key in readers}
    for i in range(10):
        order = tuple(readers) if i % 2 == 0 else tuple(reversed(readers))
        for key in order:
            times[key].append(sweep(readers[key]))
    return dict(
        fields=len(masks),
        samples_ns=times,
        median_us_per_field={
            key: round(median(values) / len(masks) / 1000, 2)
            for key, values in times.items()
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--pack", action="store_true")
    p.add_argument("--old", type=Path)
    p.add_argument("--new", type=Path)
    p.add_argument(
        "--identity", type=Path, default=Path(__file__).with_name("identity.json")
    )
    args = p.parse_args()
    if args.pack:
        pack(args.archive)
    else:
        print(
            json.dumps(
                measure(
                    args.archive,
                    args.old,
                    args.new,
                    json.loads(args.identity.read_bytes()),
                ),
                indent=2,
            )
        )
