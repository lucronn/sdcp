"""Verify the notebook bytes, eight native clocks, matched controls and photographed scores."""

import json
import subprocess
import sys
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path

from experiment import CASES, HEALTH, HERE, PINS, PRIOR, intervention, read
from outcomes import previous
from race_archives import unpack_archive
from registered_verification import rebuild, restore_attempts


def verify(assets, source, kit, output):
    kit_files = read(
        HEALTH.parent / "submission-output/public-roster/hosted-linux/inputs.json"
    )["files"]
    for name, expected in kit_files.items():
        with (kit / name).open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == expected
    rebuild(output, source, kit, HERE, PINS, CASES, intervention)
    prior = output / "previous"
    prior.mkdir()
    manifests = read(PRIOR / "archives.json")["first"]
    for name in ("control", "escape-first", "escape-fifth"):
        entry = manifests[name]
        unpack_archive(entry, assets / entry["asset"], prior / name)
    entry = read(HEALTH / "before-the-descent/archives.json")["groups"]["roads"][
        "descent1"
    ]
    unpack_archive(entry, assets / entry["asset"], prior / "descent1")
    restore_attempts(assets, output, HERE, CASES)
    subprocess.run([sys.executable, HERE / "guard_checks.py", output, kit], check=True)

    def replay(case, race, registered=False):
        cmd = [
            sys.executable,
            HERE / "compare.py",
            case,
            race,
            output / "pins" / case / "player",
            kit,
        ]
        return json.loads(
            subprocess.check_output(cmd + (["--registered"] if registered else []))
        )

    for case, expected in read(HERE / "frozen.json").items():
        base = case.replace("up-", "left-") if case.startswith("up-") else case
        assert replay(case, previous(output, base), True) == expected
    for name, expected in read(HERE / "camera-replay.json").items():
        base = "selected-" + name if name in ("target", "clean") else "left-" + name
        assert replay(expected["case"], previous(output, base)) == expected
    subprocess.run(
        [sys.executable, HERE / "outcomes.py", output, kit, "--check"], check=True
    )
    print(
        f"Verified {len(kit_files)} organizer files, all notebooks, original captures and results."
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("assets", "source", "kit", "output"):
        cli.add_argument(n, type=Path)
    args = cli.parse_args()
    verify(*(getattr(args, n).resolve() for n in ("assets", "source", "kit", "output")))
