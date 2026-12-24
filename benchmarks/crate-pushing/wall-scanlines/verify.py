"""Reconcile the two published practice archives with the notebook, camera and timing records."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

from games import HERE, read
from grade import grade
from hosted import prepare_package
from replay import file_data, photos_for


def restore(archive, destination, receipt):
    if (
        archive.stat().st_size != receipt["size"]
        or sha256(archive.read_bytes()).hexdigest() != receipt["sha256"]
    ):
        raise ValueError(f"Released bytes differ for {archive.name}")
    with tarfile.open(archive) as packed:
        packed.extractall(destination, filter="data")


def check_timings(host):
    timing = read(HERE / f"timing-{host}.json")
    assert (timing["matched_frames"], timing["matched_turns"]) == (596, 149)
    for role, pairs in timing["runs"].items():
        assert len(pairs) == 7
        for sample in pairs:
            costs = sample["per_turn_ns"]
            assert len(costs) == 149 and all(t > 0 for t in costs)
            assert [costs[0], sum(costs[:25]), sum(costs)] == [
                sample[name] for name in ("first_ns", "active_ns", "whole_ns")
            ]
        for name, reported in timing["median_ms"][role].items():
            assert median(row[name + "_ns"] for row in pairs) / 1e6 == reported
    previous, trial = (timing["median_ms"][role] for role in ("previous", "trial"))
    return {
        key: round(100 * (1 - trial[key] / previous[key]), 2)
        for key in ("active", "whole")
    }


def check(archives, model, scratch):
    assets = read(HERE / "archives.json")
    for role in ("previous", "trial"):
        prepare_package(scratch / role, role)
    sources = {role: scratch / role / "source" for role in ("previous", "trial")}
    kit = scratch / "trial/kit"
    restore(
        archives / "board-zero.tar.gz",
        scratch / "original",
        assets["board-zero.tar.gz"],
    )
    for host in ("mac", "ubuntu"):
        original = scratch / "original" / host
        packets, _ = file_data(original, host)
        pictures = photos_for(original)
        assert all(key in pictures for packet in packets for _, key in packet["recent"])
        filename = f"{host}-fresh.tar.gz"
        records = scratch / host
        restore(archives / filename, records, assets[filename])
        result = grade(records, model, sources, kit)
        assert json.loads(json.dumps(result)) == read(HERE / f"{host}-games.json")
        print(
            host,
            "camera scores reproduced, median CPU reductions (%)",
            check_timings(host),
            flush=True,
        )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "archives",
        type=Path,
        help="Directory containing the three released .tar.gz camera files",
    )
    parser.add_argument(
        "model",
        type=Path,
        help="Directory containing the pinned English eng.traineddata",
    )
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        check(args.archives.resolve(), args.model.resolve(), Path(work))
