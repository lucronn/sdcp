"""Reproduce the two practice notebooks on the old and newly recorded boards."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

from build_player import HERE, BASE, digest, read

sys.path.insert(0, str(HERE.parent / "first-shift"))
from verify_player import packets, verify_modules


def replay(path, player, pin, historical):
    with tarfile.open(path) as source:
        frames = json.load(source.extractfile("pictures.json"))
        served = json.load(source.extractfile("served.json"))
    for key in ("agent", "notebook", "falling_blocks"):
        assert pin[key] == served[key]
    replies, changes, doubles = [], [], []
    for row, (obs, logged) in zip(frames, packets(path), strict=True):
        obs.program = row["program"]
        prior = getattr(player.unfamiliar, "blocks", None)
        descent = getattr(prior, "descent", None)
        result = player.step(obs, [])
        reader = player.unfamiliar.blocks
        assert reader is not None and not reader.on_nested_grid
        action = (result.tool, result.params)
        replies.append(action)
        if descent is not None and descent.tool == "skip" and result.tool == "sequence":
            assert [step["keys"] for step in result.params["steps"]] == [
                [], ["ArrowDown"], [], ["ArrowDown"], []
            ]
            doubles.append(obs.frame)
        if action != logged:
            assert historical, (obs.frame, action, logged)
            if doubles[-1:] == [obs.frame]:
                assert logged == ("press_key", {"key": "ArrowDown"})
            changes.append(obs.frame)
    assert len(replies) == 899
    stream = json.dumps(replies, sort_keys=True).encode()
    return dict(archive=digest(path), replies=len(replies), reply_sha256=sha256(stream).hexdigest(),
                changes=changes, doubles=doubles)


def run(folder, kit, role, archived):
    sys.path[:0] = [str(folder), str(kit)]
    import agent
    import falling_blocks
    import growing_trail

    for module in (agent, falling_blocks, growing_trail):
        assert Path(module.__file__).resolve().parent == folder
    protocol = read(HERE / "protocol.json")
    builds = {"selected": read(BASE / "package.json"), "trial": read(HERE / "package.json")}
    book = folder.parent / "sdcp-contest.ipynb"
    assert digest(book) == builds[role]["notebook"]
    modules = verify_modules(folder, book.read_bytes(), builds[role], protocol["modules"][role])
    recordings = read(BASE / "results.json")["boards"] if archived else protocol["boards"]
    owner = "selected" if archived else role
    pin = dict(builds[owner], falling_blocks=protocol["modules"][owner])
    games = {}
    for case, record in recordings.items():
        path = BASE / f"{case}-trial.tar.xz" if archived else HERE / f"{case}-{role}.tar.xz"
        if archived:
            assert digest(path) == record["trial"]["archive_sha256"]
        game = replay(path, agent.Agent(), pin, archived and role == "trial")
        if archived and game["changes"]:
            assert game["doubles"] and game["changes"][0] == game["doubles"][0]
        games[case] = game
    return dict(notebook=builds[role]["notebook"], modules=len(modules), games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=lambda p: Path(p).resolve())
    parser.add_argument("kit", type=lambda p: Path(p).resolve())
    parser.add_argument("role", choices=("selected", "trial"))
    parser.add_argument("--archived", action="store_true")
    if not __debug__:
        parser.error("Run with assertions enabled")
    print(json.dumps(run(**vars(parser.parse_args())), indent=2))
