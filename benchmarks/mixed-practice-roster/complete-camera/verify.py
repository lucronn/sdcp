"""Restore the public cameras and replay both the original and steering diagnostic."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from archive import HERE, PARENT, digest, restore, verify_file
from coverage import inspect


def read(path):
    return json.loads(path.read_bytes())


def trace_digest(path):
    digest = sha256()
    with path.open("rb") as stream:
        for line in stream:
            row = json.loads(line)
            digest.update(
                (json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode()
            )
    return digest.hexdigest()


def verify(assets, source, kit, book, temp):
    pins = read(PARENT / "releases.json")["trial"]
    if digest(book) != pins["notebook"] or digest(source / "agent.py") != pins["agent"]:
        raise ValueError("Use the frozen visible-click-response notebook and source")
    for host in ("mac", "ubuntu"):
        camera = temp / ("camera-" + host)
        if host == "mac":
            restore(assets / "mac.tar.gz", assets / "mac-context.tar.gz", camera)
        else:
            archive = assets / "ubuntu-race.tar.gz"
            verify_file(archive, read(HERE / "archives.json")[archive.name])
            with tarfile.open(archive) as packed:
                packed.extractall(camera, filter="data")
        assert inspect(camera) == read(HERE / f"coverage-{host}.json")
        reported = read(HERE / f"replays-{host}.json")
        for mode, extra in (("original", []), ("empty", ["--diagnose-empty-program"])):
            dest = temp / (host + "-" + mode)
            subprocess.run(
                [
                    sys.executable,
                    HERE.parents[1] / "unfamiliar-paddle/camera_replay.py",
                    camera,
                    book,
                    dest,
                    "--official",
                    kit,
                    "--practice-source",
                    source,
                    *extra,
                ],
                check=True,
            )
            reproduced = read(dest / "comparison.json")
            expected = reported[mode]
            for field in (
                "mode",
                "status",
                "verified_requests",
                "matching_controls",
                "notebook",
                "episodes",
                "first_difference",
            ):
                if reproduced[field] != expected[field]:
                    raise ValueError(f"{host} {mode} replay differs in {field}")
            if trace_digest(dest / "comparisons.jsonl") != expected["trace_sha256"]:
                raise ValueError(f"{host} {mode} per-turn trace differs")
            print(
                host,
                mode,
                reproduced["matching_controls"],
                "/",
                reproduced["verified_requests"],
                flush=True,
            )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("archives", "practice_source", "official", "notebook"):
        cli.add_argument(arg, type=Path)
    a = cli.parse_args()
    with TemporaryDirectory() as temp:
        verify(
            a.archives.resolve(),
            a.practice_source.resolve(),
            a.official.resolve(),
            a.notebook.resolve(),
            Path(temp),
        )
