"""Rebuild camera-registered steering probes and verify their native archives."""

import subprocess
import sys
import tarfile
from hashlib import file_digest

from race import build_case, read
from race_archives import unpack_archive


def rebuild(output, source, kit, study, parent, cases, intervention):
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


def audit_archive(assets, entry, folder, build, study, case):
    unpack_archive(entry, assets / entry["asset"], folder)
    for name in ("kit", "player"):
        (folder / name).symlink_to(build / name, target_is_directory=True)
    previous = read(folder / "player-audit.json")
    subprocess.run(
        [sys.executable, study / "experiment.py", folder, case, "--audit"], check=True
    )
    assert read(folder / "player-audit.json") == previous


def restore_attempts(assets, output, study, cases):
    manifest = read(study / "archives.json")
    assert set(manifest["first"]) == set(cases)
    repeats = read(study / "repeats.json") if (study / "repeats.json").exists() else []
    assert set(manifest.get("repeat", {})) == set(repeats)
    for group, attempts in manifest.items():
        (output / group).mkdir()
        for case, entry in attempts.items():
            audit_archive(
                assets,
                entry,
                output / group / case,
                output / "pins" / case,
                study,
                case,
            )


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
    rebuild(output, source, kit, study, parent, cases, intervention)
    historic = read(parent / "archives.json")["groups"]["roads"][road]
    original = output / "original"
    unpack_archive(historic, assets / historic["asset"], original)
    restore_attempts(assets, output, study, cases)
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
