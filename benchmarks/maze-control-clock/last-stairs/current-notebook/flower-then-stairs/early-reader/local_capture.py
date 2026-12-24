"""Capture a native maze pair while reusing verified pictures from the earlier public January game."""

from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from pack_pair import digest, zstd_members

BENCH = next(p for p in HERE.parents if p.name == "benchmarks")

REFERENCE_SHA = "36e505eb49035393dd28cd456cc5ea376e982143333745fba826089135fd99e5"


def index(archive):
    if digest(archive) != REFERENCE_SHA:
        raise ValueError("Different public reference camera")
    known = {}
    members = {}
    with zstd_members(archive) as tar:
        for entry in tar:
            p = PurePosixPath(entry.name)
            if (
                len(p.parts) != 3
                or p.parts[1] != "decision-pictures"
                or p.suffix != ".jpg"
            ):
                continue
            key = p.stem
            if entry.islnk():
                assert members[entry.linkname] == key
            else:
                assert (
                    entry.isfile()
                    and file_digest(tar.extractfile(entry), "sha256").hexdigest() == key
                )
                known[key] = entry.size
            assert entry.name not in members
            members[entry.name] = key
    return dict(archive=REFERENCE_SHA, pictures=known)


def play(stage, output, recorded):
    camera_tools = str(BENCH / "flight-closing/stock-clock")
    sys.path.insert(0, camera_tools)
    try:
        import capture
    finally:
        sys.path.remove(camera_tools)

    pins = json.loads((HERE / "builds.json").read_bytes())
    role = "release" if output.name == "january-released" else "trial"
    assert output.name in ("january-released", "january-trial")
    assert digest(stage / "sdcp-contest.ipynb") == pins[role]["notebook"]
    assert digest(stage / "source/agent.py") == pins[role]["agent"]
    assert recorded["archive"] == REFERENCE_SHA
    known = recorded["pictures"]
    original = capture.save_picture
    reused = set()
    new = set()

    def retain(folder, jpeg, reference=None):
        key = sha256(jpeg).hexdigest()
        if key in known:
            assert known[key] == len(jpeg)
            folder.mkdir(exist_ok=True)
            reused.add(key)
            return key
        new.add(key)
        return original(folder, jpeg, reference)

    try:
        with patch.object(capture, "save_picture", retain):
            capture.capture(stage, output, 10, game="blarglike")
    finally:
        if (output / "last-pair.json").is_file():
            (output / "camera-reference.json").write_text(
                json.dumps(
                    dict(
                        reference=REFERENCE_SHA, reused=sorted(reused), new=sorted(new)
                    ),
                    indent=2,
                )
                + "\n"
            )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="operation", required=True)
    ix = sub.add_parser("index")
    ix.add_argument("archive", type=Path)
    ix.add_argument("output", type=Path)
    run = sub.add_parser("play")
    run.add_argument("stage", type=Path)
    run.add_argument("output", type=Path)
    run.add_argument("reference_index", type=Path)
    a = p.parse_args()
    if a.operation == "index":
        a.output.write_text(json.dumps(index(a.archive), sort_keys=True) + "\n")
    else:
        play(
            a.stage.resolve(),
            a.output.resolve(),
            json.loads(a.reference_index.read_bytes()),
        )
