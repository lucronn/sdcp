"""Replay all scheduled decisions through the installed notebook's game selector."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from contextlib import contextmanager
from unittest.mock import patch

from build_player import HERE, SELECTED, digest, read

FIRST = HERE.parent / "first-shift"
sys.path.insert(0, str(FIRST))
from verify_player import packets, verify_modules


def replay(path, player, camera_pin):
    with tarfile.open(path) as source:
        frames = json.load(source.extractfile("pictures.json"))
        served = json.load(source.extractfile("served.json"))
    for key in ("agent", "notebook", "falling_blocks"):
        assert camera_pin[key] == served[key]
    turns = []
    for row, (obs, recorded) in zip(frames, packets(path), strict=True):
        obs.program = row["program"]
        result = player.step(obs, [])
        assert player.unfamiliar.blocks and not player.unfamiliar.blocks.on_nested_grid
        turns.append((obs.frame, (result.tool, result.params), recorded))
    assert len(turns) == 899
    differences = [dict(frame=frame, recorded=expected, reply=reply)
                   for frame, reply, expected in turns if reply != expected]
    replies = json.dumps([reply for _, reply, _ in turns], sort_keys=True).encode()
    return dict(archive=digest(path), replies=len(turns), reply_sha256=sha256(replies).hexdigest(),
                differences=len(differences), first=differences[0] if differences else None)


@contextmanager
def recoveries(module, role):
    events = []
    if role == "selected":
        yield events
        return
    original = module.cleared_entry

    def record(obs, *args):
        settled = original(obs, *args)
        if settled is not None:
            events.append(dict(frame=obs.frame, pile=sorted(settled)))
        return settled

    with patch.object(module, "cleared_entry", record):
        yield events


def run(folder, kit, role, archived):
    sys.path[:0] = [str(folder), str(kit)]
    import agent
    import falling_blocks
    import growing_trail

    for module in (agent, falling_blocks, growing_trail):
        assert Path(module.__file__).resolve().parent == folder
    protocol = read(HERE / "protocol.json")
    pins = read((SELECTED if role == "selected" else HERE) / "package.json")
    book = folder.parent / "sdcp-contest.ipynb"
    assert digest(book) == pins["notebook"]
    module_hash = protocol["modules"][role]
    files = verify_modules(folder, book.read_bytes(), pins, module_hash)
    games = {}
    if archived:
        cameras = read(FIRST / "results.json")["games"]
    else:
        cameras = protocol["boards"]
    for case in cameras:
        if archived:
            path = FIRST / f"{case}-trial.tar.xz"
            previous = cameras[case]["trial"]
            assert digest(path) == previous["archive_sha256"]
            camera = dict(previous, agent=previous["source"])
        else:
            path = HERE / f"{case}-{role}.tar.xz"
            camera = dict(pins, falling_blocks=module_hash)
        with recoveries(falling_blocks, role) as events:
            game = replay(path, agent.Agent(), camera)
        if archived and role == "trial" and case == protocol["goals"]["diagnostic"]:
            assert game["first"] == dict(frame=2652, recorded=("skip", {}),
                                         reply=("press_key", {"key": "ArrowUp"}))
            assert [event["frame"] for event in events] == [2652]
        else:
            assert not game["differences"], (path.name, game["first"])
            if archived:
                assert not events
        games[case] = dict(game, recoveries=events)
    return dict(notebook=pins["notebook"], modules=len(files), games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=lambda p: Path(p).resolve())
    cli.add_argument("kit", type=lambda p: Path(p).resolve())
    cli.add_argument("role", choices=("selected", "trial"))
    cli.add_argument("--archived", action="store_true")
    if not __debug__:
        cli.error("Run with assertions enabled")
    print(json.dumps(run(**vars(cli.parse_args())), indent=2))
