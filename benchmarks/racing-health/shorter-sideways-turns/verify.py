"""Restore each native capture from the release and reproduce the published results."""

from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import sys, subprocess
from experiment import HERE, HEALTH, PARENT, PREVIOUS, CASES, ROADS, intervention, read
from registered_verification import rebuild, restore_attempts
from race_archives import unpack_archive


def verify(assets, previous, source, kit, output):
    inputs = read(
        HEALTH.parent / "submission-output/public-roster/hosted-linux/inputs.json"
    )["files"]
    for name, digest in inputs.items():
        with (kit / name).open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == digest
    rebuild(output, source, kit, HERE, PARENT, CASES, intervention)
    root = output / "historical"
    root.mkdir()
    ref = read(PREVIOUS / "archives.json")
    prev = read(PREVIOUS / "results.json")["roads"]
    for road in ROADS:
        group = prev[road]["selected"]
        (root / group).mkdir(exist_ok=True)
        item = ref["groups"][group][road]
        unpack_archive(item, previous / item["asset"], root / group / road)
    player = output / "pins/control-held2/player"
    subprocess.run(
        [sys.executable, HERE / "register.py", root, player, kit, "--check"], check=True
    )
    restore_attempts(assets, output, HERE, CASES)
    subprocess.run(
        [sys.executable, HERE / "measure.py", output, root, player, kit, "--check"],
        check=True,
    )
    print(
        f"Verified {len(inputs)} organizer files, six rebuilt notebooks and all measured native runs."
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    names = ("assets", "previous", "source", "kit", "output")
    for name in names:
        p.add_argument(name, type=Path)
    a = p.parse_args()
    verify(*(getattr(a, n).resolve() for n in names))
