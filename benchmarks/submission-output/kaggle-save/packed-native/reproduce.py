"""Rebuild the compact notebook and check the four archived starter games from public assets."""

import argparse
import json
import struct
import sys
import tarfile
from hashlib import sha256
from pathlib import Path
from runpy import run_path

from verify import verify

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
LINUX = BENCH / "numbered-tiles/keyboard-shortcuts/native-route-pilot/linux"
READERS = BENCH / "maze-reserves/visible-charge/last-point/kaggle"


def read(path):
    return json.loads(path.read_bytes())


def restored_games(archive, dest):
    with tarfile.open(archive) as packed:
        packed.extractall(dest, filter="data")
    return dest / "current"


def reproduce(work):
    work.mkdir(parents=True, exist_ok=False)
    cache = work / "downloads"
    cache.mkdir()
    evidence = run_path(str(READERS / "records.py"))

    def download(study, name):
        archives = read(study / "archives.json")
        return evidence["require_asset"](
            cache, archives["release"], name, archives["files"]
        )

    selected = work / "previous"
    stage = run_path(
        str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py")
    )["stage"]
    stage(
        selected, notebook_release=read(HERE / "release.json"), keep_source_archive=True
    )
    sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
    from release_package import package

    root = work / "rebuilt"
    record = package(
        selected / "practice-source.tar.gz",
        selected / "kit",
        root,
        study=HERE,
        patch_name="builder.patch",
        test_pattern="test_packed_native_sources.py",
    )
    if record != read(HERE / "package.json"):
        raise ValueError("The rebuilt source, notebook or installed suite differs")
    for name in ("sdcp-contest.ipynb", "practice-source.tar.gz"):
        if download(HERE, name).read_bytes() != (root / name).read_bytes():
            raise ValueError("Published release differs from the rebuilt file " + name)
    book = root / "sdcp-contest.ipynb"
    if verify(selected / "sdcp-contest.ipynb", book) != read(HERE / "equivalence.json"):
        raise ValueError("The compact notebook differs from the qualified game code")
    hosted = read(HERE / "hosted.json")
    evidence["restore_notebook"](book, hosted, work / "kaggle-returned.ipynb")
    helpers = read(HERE / "helpers.json")["helpers"]
    with tarfile.open(download(HERE, "kaggle-native-helpers.tar.gz")) as native:
        if sorted(native.getnames()) != sorted(helpers):
            raise ValueError("The Kaggle save produced a different helper set")
        for name, pin in helpers.items():
            raw = native.extractfile(name).read()
            if (
                len(raw) != pin["bytes"]
                or sha256(raw).hexdigest() != pin["sha256"]
                or raw[:7] != b"\x7fELF\x02\x01\x01"
                or struct.unpack_from("<HH", raw, 16) != (3, 62)
            ):
                raise ValueError("Invalid Kaggle native output " + name)
    if (
        sha256((HERE / "hosted-placeholder.parquet").read_bytes()).hexdigest()
        != hosted["output"]["sha256"]
    ):
        raise ValueError("Different hosted Parquet output")
    old = restored_games(
        download(LINUX, "linux-qualification-mac-stock.tar.gz"), work / "old-games"
    )
    returned = restored_games(
        download(HERE, "mac-returned-stock.tar.gz"), work / "returned-games"
    )
    sys.path.insert(0, str(BENCH / "submission-output/kaggle-save"))
    from recheck_circuit import acknowledgments

    roster = run_path(str(BENCH / "crate-pushing/goal-check/roster.py"))
    previous = read(HERE / "release.json")["notebook"]
    normal = restored_games(
        download(HERE, "mac-normal-stock.tar.gz"), work / "normal-games"
    )
    observed = roster["read_circuit"](returned, hosted["returned_sha256"])
    published = read(HERE / "returned-circuit.json")
    for folder, field in ((old, "games"), (normal, "normal_entry_games")):
        baseline = roster["read_circuit"](folder, previous)
        rows = roster["compare_circuits"](baseline, observed)
        for game, row in rows.items():
            left, right = (
                acknowledgments(baseline[game][0]),
                acknowledgments(observed[game][0]),
            )
            if left.keys() != right.keys() or len(right) != 148 or not row["qualifies"]:
                raise ValueError(
                    "Different controls, pictures, score or missing input receipts in "
                    + game
                )
            different = [
                {
                    "observation_frame": frame,
                    "previous": list(left[frame]),
                    "returned": list(right[frame]),
                }
                for frame in sorted(left)
                if left[frame] != right[frame]
            ]
            expected = (
                published["archived_receipt_differences"][game]
                if field == "games"
                else []
            )
            if different != expected:
                raise ValueError("Different recorded acknowledgment timings in " + game)
            row["matching_acknowledgments"] = len(right) - len(different)
        if rows != published[field]:
            raise ValueError("Starter circuit differs from the published scorecard")
    print(
        "Rebuilt the published notebook and reproduced all four starter games from their original records."
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    reproduce(cli.parse_args().work.resolve())
