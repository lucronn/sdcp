"""Rebuild the five notebooks and check the published organizer captures in a new directory."""

from argparse import ArgumentParser
from hashlib import file_digest, sha256
from pathlib import Path
import subprocess
import sys
import tarfile

from experiment import CASES, HERE, ROAD, build_case, intervention, read
from refill_results import attempts
from race_archives import unpack_archive


def verify(assets, source, kit, output):
    pins = read(HERE / "release.json")
    with source.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == pins["source"]
    for path, digest in read(
        HERE.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json"
    )["files"].items():
        assert sha256((kit / path).read_bytes()).hexdigest() == digest
    output.mkdir()
    base = output / "base"
    base.mkdir()
    (base / "kit").symlink_to(kit, target_is_directory=True)
    with tarfile.open(source) as archive:
        archive.extractall(base / "source", filter="data")
    for case, identity in read(HERE / "builds.json").items():
        assert build_case(base, output / "pins" / case, case, intervention) == identity
    manifest = read(HERE / "archives.json")
    original = output / "original"
    historic = read(HERE.parent / "before-the-descent/archives.json")["groups"][
        "roads"
    ][ROAD]
    unpack_archive(historic, assets / historic["asset"], original)
    for group, case, folder in attempts(output):
        item = manifest[group][case]
        folder.parent.mkdir(exist_ok=True)
        unpack_archive(item, assets / item["asset"], folder)
        for name in ("player", "kit"):
            (folder / name).symlink_to(
                output / "pins" / case / name, target_is_directory=True
            )
        previous = read(folder / "player-audit.json")
        subprocess.run(
            [sys.executable, HERE / "experiment.py", folder, case, "--audit"],
            check=True,
        )
        assert read(folder / "player-audit.json") == previous
    assert set(manifest["first"]) == set(CASES)
    entrant = output / "pins/control/player"
    old = original / (ROAD + "-trial")
    subprocess.run(
        [sys.executable, HERE / "reach.py", old, entrant, kit, "--check"], check=True
    )
    subprocess.run(
        [
            sys.executable,
            HERE / "refill_results.py",
            output,
            old,
            entrant,
            kit,
            "--check",
        ],
        check=True,
    )
    print(
        "Five notebook identities, native clocks, steering, cameras and life scores reproduced."
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("assets", "source", "kit", "fresh_output"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    verify(
        *(getattr(a, k).resolve() for k in ("assets", "source", "kit", "fresh_output"))
    )
