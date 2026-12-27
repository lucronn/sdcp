"""Verify the practice download and replay four boards through its full game selector."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from urllib.request import urlopen

from review import HERE, packets, read


def verify_install(folder, expected):
    from notebook_imports import python_cells

    pin = read(HERE / "candidate.json")
    url = f"https://github.com/lucronn/sdcp/releases/download/{pin['release']}/sdcp-contest.ipynb"
    with urlopen(url, timeout=30) as response:
        book = response.read()
    package = read(HERE / "package.json")
    assert sha256(book).hexdigest() == pin["notebook"] == package["notebook"]
    cells = json.loads(book)
    assert len(cells["cells"]) == 31
    files = {}
    for name, body in python_cells(cells):
        assert name not in files and (folder / name).read_bytes() == body
        files[name] = sha256(body).hexdigest()
    assert len(files) == 29 and files["agent.py"] == package["agent"]
    assert files["falling_blocks.py"] == expected
    assert sorted(path.name for path in folder.glob("*.so")) == package["native_helpers"]


def verify(folder, kit):
    sys.path[:0] = [str(folder), str(kit)]
    protocol = read(HERE / "protocol.json")
    verify_install(folder, protocol["modules"]["trial"])
    from agent import Agent

    player = Agent()
    records = read(HERE / "controls.json")["games"]
    for case in protocol["boards"]:
        name = case + "-trial"
        path = HERE / (name + ".tar.xz")
        assert sha256(path.read_bytes()).hexdigest() == records[name]["archive_sha256"]
        with tarfile.open(path) as archive:
            frames = json.load(archive.extractfile("pictures.json"))
        for row, (obs, expected) in zip(frames, packets(path), strict=True):
            obs.program = row["program"]
            reply = player.step(obs, [])
            assert (reply.tool, reply.params) == expected, (name, obs.frame)
        assert len(frames) == records[name]["replies"]
        print(name, len(frames), "matching replies")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Installed and compiled candidate source")
    parser.add_argument("kit", type=Path, help="Organizer kit")
    if not __debug__:
        parser.error("Run with assertions enabled")
    args = parser.parse_args()
    verify(args.folder.resolve(), args.kit.resolve())
