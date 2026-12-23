"""Rebuild the three frozen notebooks and reproduce the comparison from released recordings."""

from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import subprocess
import sys
import tarfile

from choices import CASES, HERE, ROAD
from experiment import PARENT, build_case, intervention, read
from race_archives import unpack_archive


def verify(assets, source, kit, output):
    output.mkdir()
    pins = read(PARENT / "release.json")
    with source.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == pins["source"]
    base = output / "base"
    base.mkdir()
    with tarfile.open(source) as archive:
        archive.extractall(base / "source", filter="data")
    (base / "kit").symlink_to(kit, target_is_directory=True)
    identities = read(HERE / "builds.json")
    for case in CASES:
        assert (
            build_case(base, output / "pins" / case, case, intervention)
            == identities[case]
        )
    manifest = read(HERE / "archives.json")
    historic = read(PARENT / "archives.json")["groups"]["roads"][ROAD]
    original = output / "original"
    unpack_archive(historic, assets / historic["asset"], original)
    assert set(manifest["first"]) == set(CASES)
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").exists() else []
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
                [sys.executable, HERE / "experiment.py", folder, case, "--audit"],
                check=True,
            )
            assert read(folder / "player-audit.json") == previous
    subprocess.run(
        [
            sys.executable,
            HERE / "timing.py",
            output,
            original / (ROAD + "-release"),
            output / "pins/control/player",
            kit,
            "--check",
        ],
        check=True,
    )
    print(
        "Rebuilt three notebooks and reproduced the published clocks, controls, pictures and scores."
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for k in ("assets", "source", "kit", "new_output"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    verify(
        a.assets.resolve(), a.source.resolve(), a.kit.resolve(), a.new_output.resolve()
    )
