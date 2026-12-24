"""Recheck a published native pair with bounded local space using two original archive reads."""

from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
import json
from urllib.parse import quote
from urllib.request import urlopen

import zstandard

from qualification import HERE, read

sys.path.insert(0, str(HERE.parents[1]))
from audit_archive import audit_members


class CheckedDownload:
    def __init__(self, source):
        self.source = source
        self.hash = sha256()
        self.size = 0

    def read(self, size):
        chunk = self.source.read(size)
        self.hash.update(chunk)
        self.size += len(chunk)
        return chunk


def verify(stages, board, attempt):
    native = HERE / "native" / attempt / board
    receipt = read(native / "archive.json")
    tag = read(HERE / "download.json")["release"]
    name = receipt["asset"]
    assert name == f"{attempt}-{board}.tar.zst"
    url = f"https://github.com/lucronn/sdcp/releases/download/{quote(tag, safe='')}/{quote(name, safe='')}"
    passes = 0

    @contextmanager
    def members(_):
        nonlocal passes
        with urlopen(url, timeout=120) as response:
            download = CheckedDownload(response)
            with zstandard.ZstdDecompressor().stream_reader(
                download, read_across_frames=True, closefd=False
            ) as decoded:
                with tarfile.open(fileobj=decoded, mode="r|") as tar:
                    yield tar
                while decoded.read(128 * 1024):
                    pass
            if (
                download.size != receipt["bytes"]
                or download.hash.hexdigest() != receipt["sha256"]
            ):
                raise ValueError(
                    "Downloaded recording differs from the published native receipt"
                )
            passes += 1

    schedule = (
        HERE.parent / "january-schedule.json"
        if board == "january"
        else HERE / "short.json"
    )
    clocks = {}
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        result, storage = audit_members(
            stages,
            name,
            board,
            HERE / "builds.json",
            schedule,
            members=members,
            work_dir=work,
        )
        for role, suffix in (("release", "released"), ("trial", "trial")):
            with (work / (board + "-" + suffix) / "turns.jsonl").open() as log:
                turns = [json.loads(line) for line in log]

            def reply(turn):
                return {"frame": turn["frame"], "round_trip_ms": turn["relay_ms"]}

            gaps = [
                {"after": reply(left), "next_frame": right["frame"]}
                for left, right in zip(turns, turns[1:])
                if left["frame"] + left["grid_frames"] != right["frame"]
            ]
            clocks[role] = {
                "opening": [reply(t) for t in turns[:2]],
                "slowest": reply(max(turns, key=lambda t: t["relay_ms"])),
                "gaps": gaps,
            }
    if result != read(native / "scores.json") or passes != 2:
        raise ValueError("The re-read scorecard differs from the native recording")
    return dict(
        sha256=receipt["sha256"],
        checked_reads=passes,
        scores_match=True,
        clocks=clocks,
        **storage,
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("stages", type=Path)
    p.add_argument("board")
    p.add_argument("--attempt", choices=("first", "repeat"), default="first")
    a = p.parse_args()
    print(json.dumps(verify(a.stages.resolve(), a.board, a.attempt), indent=2))
