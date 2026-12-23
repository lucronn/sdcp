"""Rebuild camera-registered steering probes and verify their native archives."""

import subprocess
import sys
import tarfile
from hashlib import file_digest

from race import build_case, read
from race_archives import unpack_archive


def verify_runs(
    assets,
    source,
    kit,
    output,
    *,
    study,
    parent,
    cases,
    road,
    intervention,
    measurement,
):
    output.mkdir()
    pins = read(parent / "release.json")
    with source.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == pins["source"]
    base = output / "base"
    base.mkdir()
    with tarfile.open(source) as archive:
        archive.extractall(base / "source", filter="data")
    (base / "kit").symlink_to(kit, target_is_directory=True)
    identities = read(study / "builds.json")
    for case in cases:
        assert (
            build_case(base, output / "pins" / case, case, intervention)
            == identities[case]
        )
    manifest = read(study / "archives.json")
    historic = read(parent / "archives.json")["groups"]["roads"][road]
    original = output / "original"
    unpack_archive(historic, assets / historic["asset"], original)
    assert set(manifest["first"]) == set(cases)
    repeats = read(study / "repeats.json") if (study / "repeats.json").exists() else []
    assert set(manifest.get("repeat", {})) == set(repeats)
    for group, attempts in manifest.items():
        (output / group).mkdir()
        for case, entry in attempts.items():
            folder = output / group / case
            unpack_archive(entry, assets / entry["asset"], folder)
            build = output / "pins" / case
            for name in ("kit", "player"):
                (folder / name).symlink_to(build / name, target_is_directory=True)
            previous = read(folder / "player-audit.json")
            subprocess.run(
                [sys.executable, study / "experiment.py", folder, case, "--audit"],
                check=True,
            )
            assert read(folder / "player-audit.json") == previous
    subprocess.run(
        [
            sys.executable,
            study / measurement,
            output,
            original / (road + "-release"),
            output / "pins/control/player",
            kit,
            "--check",
        ],
        check=True,
    )
    print(
        f"Rebuilt {len(cases)} notebooks and reproduced the published clocks, controls, pictures and scores."
    )
