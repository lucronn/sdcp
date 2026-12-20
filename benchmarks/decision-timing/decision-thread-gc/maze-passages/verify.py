"""Rebuild both source trees and check the recorded comparisons and registry selection."""

import argparse
import json
import os
import subprocess
import sys
import tarfile
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from build import PARENT, build
from check import HERE, packed, qualify, read

ASSET = "b1fe2ed77fcd55a896c1b52927ec9ceff0f4c0fa49386840095b6927d4c06029"


def extract_modules(raw, dest):
    for cell in json.loads(raw)["cells"]:
        text = "".join(cell["source"])
        if text.startswith("%%writefile "):
            header, body = text.split("\n", 1)
            name = header.removeprefix("%%writefile ")
            assert Path(name).name == name
            (dest / name).write_text(body)


def verify(asset):
    decision = qualify()
    assert decision == read(HERE / "qualification.json")
    video = json.loads(
        subprocess.check_output([sys.executable, HERE / "check_movie.py"])
    )
    assert video == read(HERE / "video.json")
    ident = read(HERE / "identity.json")
    assert read(HERE / "gates.json") == read(HERE.parent / "gates.json")
    stage = read(HERE / "builds.json")
    for host in ("mac", "linux"):
        receipt = read(HERE / (host + "-build.json"))
        assert receipt == dict(
            notebook=ident["candidate"],
            builder=stage["builder_after"],
            served=ident["agent"],
            grid_routes=ident["module"],
        )
    assert stage["builder_before"] == stage["builder_after"]
    with TemporaryDirectory() as work:
        directory = Path(work)
        candidate = directory / "candidate.ipynb"
        assert build(PARENT, candidate) == ident
        assert candidate.read_bytes() == (HERE / "candidate.ipynb").read_bytes()
        candidate_snapshot = read(HERE / "mac-pairs.json")["verify"]
        for role, book in (("parent", PARENT), ("candidate", candidate)):
            runtime = directory / role
            runtime.mkdir()
            extract_modules(book.read_bytes(), runtime)
            # The isolated path requires only Pillow, with optional NumPy.
            command = [
                sys.executable,
                HERE / "replay.py",
                "verify",
                runtime,
                runtime,
                runtime,
                runtime,
                runtime,
                HERE / "queries.json",
            ]
            observed = json.loads(subprocess.check_output(command))
            assert observed == candidate_snapshot[role]
            subprocess.run(
                [sys.executable, HERE / "room_scores.py"],
                env=dict(os.environ, PYTHONPATH=str(runtime)),
                check=True,
            )
            if role == "candidate":
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "unittest",
                        "discover",
                        "-s",
                        str(HERE),
                        "-p",
                        "test_passages.py",
                    ],
                    env=dict(os.environ, PYTHONPATH=str(runtime)),
                    check=True,
                )
    expected = (
        decision["candidate"] if decision["selection_supported"] else decision["parent"]
    )
    for host in ("mac", "linux"):
        snapshot = read(HERE / (host + "-registry.json"))
        assert snapshot["host"] == host and snapshot["active_sha256"] == expected
        assert snapshot["target"] == f"by-sha256/{expected}.ipynb"
        receipt = snapshot["receipt"]
        if decision["selection_supported"]:
            assert receipt["host"] == host and receipt["previous"] == decision["parent"]
            assert (
                receipt["notebook"] == expected
                and receipt["target"] == snapshot["target"]
            )
            assert (
                receipt["source"] == ident["agent"]
                and receipt["module"] == ident["module"]
            )
            assert receipt["project_tests"] == decision["hosts"][host]["tests"]
            assert receipt["qualified_sample_turns"] == 596
            assert (
                receipt["qualification_sha256"]
                == sha256((HERE / "qualification.json").read_bytes()).hexdigest()
            )
        else:
            assert receipt is None
    if asset:
        assert sha256(asset.read_bytes()).hexdigest() == ASSET
        turns = packed(HERE.parent / "linux/circuit.json.gz")["games"]["blarglike"][
            "turns"
        ][:128]
        needed = {t["image_sha256"] for t in turns}
        seen = set()
        with tarfile.open(asset, "r|xz") as archive:
            for member in archive:
                if member.name.startswith("pictures/") and member.isfile():
                    digest = sha256(archive.extractfile(member).read()).hexdigest()
                    assert (
                        member.name == f"pictures/{digest}.jpg" and digest not in seen
                    )
                    seen.add(digest)
        assert needed == seen
    return dict(
        selected=expected,
        selection_supported=decision["selection_supported"],
        missed=[k for k, v in decision["criteria"].items() if not v],
        image_archive_checked=bool(asset),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.asset), indent=2))
