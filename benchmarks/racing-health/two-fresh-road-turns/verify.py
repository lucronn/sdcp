"""Rebuild the four notebooks, restore the raw races and verify the photographed results."""

import subprocess
import sys
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path

from experiment import (
    CASES,
    HEALTH,
    HERE,
    PARENT,
    PRIOR,
    TARGETS,
    SPEED_ROADS,
    intervention,
    read,
)
from race_archives import unpack_archive
from registered_verification import audit_archive, rebuild, restore_attempts
from native_speed import groups
from speed_notebook import build as build_speed


def verify(assets, previous_assets, source, kit, output):
    files = read(
        HEALTH.parent / "submission-output/public-roster/hosted-linux/inputs.json"
    )["files"]
    for name, expected in files.items():
        with (kit / name).open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == expected
    rebuild(output, source, kit, HERE, PARENT, CASES, intervention)
    old = output / "original"
    old.mkdir()
    entries = read(PRIOR / "fresh-archives.json")["fresh"]
    for road in TARGETS:
        case = "selected-" + road
        entry = entries[case]
        unpack_archive(entry, previous_assets / entry["asset"], old / case)
    subprocess.run(
        [
            sys.executable,
            HERE / "register.py",
            old,
            output / "pins/selected-held6/player",
            kit,
            "--check",
        ],
        check=True,
    )
    restore_attempts(assets, output, HERE, CASES)
    subprocess.run(
        [sys.executable, HERE / "outcomes.py", output, kit, "--check"], check=True
    )
    subprocess.run(
        [sys.executable, HERE / "next_cameras.py", output, kit, "--check"], check=True
    )
    subprocess.run(
        [sys.executable, HERE / "route_checks.py", output, kit, "--check"], check=True
    )
    speed_pins = output / "speed-pins"
    assert build_speed(output / "base", speed_pins) == read(HERE / "speed-builds.json")
    older = output / "camera-original"
    older.mkdir()
    records = read(PRIOR / "archives.json")
    historical = read(PRIOR / "results.json")["selected"]
    speed_manifest = read(HERE / "speed-archives.json")
    assert {(g, n) for g, v in speed_manifest.items() for n in v} == {
        (g, n) for n in SPEED_ROADS for g in groups(n)
    }
    for case in SPEED_ROADS:
        parent = case.replace("ranked-", "camera-")
        group, name = historical[parent].split("/")
        entry = records[group][name]
        unpack_archive(entry, previous_assets / entry["asset"], older / parent)
        for group in groups(case):
            folder = output / group / case
            folder.parent.mkdir(exist_ok=True)
            audit_archive(
                assets,
                speed_manifest[group][case],
                folder,
                speed_pins / "ranked",
                HERE,
                case,
            )
    subprocess.run(
        [sys.executable, HERE / "native_speed.py", output, kit, "--check"], check=True
    )
    subprocess.run(
        [sys.executable, HERE / "speed_replay.py", older, speed_pins, kit, "--check"],
        check=True,
    )
    print(
        f"Verified {len(files)} organizer files, both registered turns, all rebuilt notebooks and native race measurements."
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("assets", "previous_assets", "source", "kit", "output"):
        cli.add_argument(n, type=Path)
    a = cli.parse_args()
    verify(
        *(
            getattr(a, n).resolve()
            for n in ("assets", "previous_assets", "source", "kit", "output")
        )
    )
