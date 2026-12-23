"""Restore the public evidence, rebuild both notebooks and check each archived practice."""

import os
import subprocess
import sys
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory

from portable_results import HEALTH, HERE, ROLES, measure, read, summarize
from pair_results import verifier
from restore_descent import replay
from stock import mac_circuit


def verify(assets, kit, output):
    expected = read(
        HEALTH.parent / "submission-output/public-roster/hosted-linux/inputs.json"
    )["files"]
    for name, digest in expected.items():
        with (kit / name).open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == digest
    manifest = read(HERE / "archives.json")
    package = {"package": manifest["package"], "groups": {}}
    verifier.restore_archives(assets, output, package)
    trial = replay(assets, output, kit, package, study=HERE)
    schedule = read(HERE / "courses.json")
    registered = [*schedule["primary"], *schedule["unseen"]]
    groups = manifest["groups"]
    assert set(groups["roads"]) == set(registered)
    assert set(groups.get("repeat", {})) == set(read(HERE / "repeats.json"))
    rows = {}
    used = set()
    for road in registered:
        with TemporaryDirectory(dir=output) as scratch:
            run = Path(scratch) / "race"
            captures = {
                key: {road: entries[road]}
                for key, entries in groups.items()
                if road in entries
            }
            verifier.restore_archives(assets, run, {"groups": captures, "package": {}})
            for group in captures:
                folder = run / group / road
                (folder / "kit").symlink_to(kit, target_is_directory=True)
                for role in ROLES:
                    (folder / role).symlink_to(
                        trial.parent / role, target_is_directory=True
                    )
                    path = folder / (role + "-audit.json")
                    original = read(path)
                    subprocess.run(
                        [
                            sys.executable,
                            HEALTH / "racing-side-clearance/courses.py",
                            folder,
                            road,
                            "--audit",
                            role,
                        ],
                        check=True,
                        env={**os.environ, "SDCP_CLEARANCE_STUDY": HERE.name},
                    )
                    assert original == read(path)
            rows[road], crops = measure(run, trial, kit, single_road=road)
            used.update(crops)
            print(f"Verified {road} from its archives.", flush=True)
    assert used == set(read(HERE / "score-labels.json"))
    assert summarize(rows, schedule, read(HERE / "references.json")) == read(
        HERE / "results.json"
    )
    with TemporaryDirectory(dir=output) as scratch:
        mac = Path(scratch) / "openings"
        verifier.restore_archives(
            assets, mac, {"groups": {}, "package": {}, "mac": manifest["mac"]}
        )
        assert mac_circuit(mac, read(HERE / "builds.json")) == read(
            HERE / "mac-openings.json"
        )
    pairs = sum(len(rows) for rows in manifest["groups"].values())
    print(
        f"Verified {len(expected)} organizer files, two rebuilt notebooks, {pairs} native race pairs and four Mac game openings."
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("assets", "kit", "new_output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    verify(args.assets.resolve(), args.kit.resolve(), args.new_output.resolve())
