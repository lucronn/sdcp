"""Check the normal game router on a second board reader and three other cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace

from make import BENCH, HERE
from decisions import PAIRS, load

OTHER = BENCH / "worded-game-starts"
CAMERAS = OTHER / "block-court/shift-descent/pending-shifts"
Episode = run_path(str(OTHER / "results.py"))["Episode"]


def run(sources, protocol=HERE / "protocol.json"):
    pins = json.loads(protocol.read_bytes())
    sys.path.insert(0, str(sources["selected"]))
    import agent

    modules = {}
    for role, folder in sources.items():
        assert sha256((folder / "falling_blocks.py").read_bytes()).hexdigest() == pins["modules"][role]
        assert (folder / "agent.py").read_bytes() == Path(agent.__file__).read_bytes()
        modules[role] = load("blocks_" + role, folder)
    notebook = json.loads((CAMERAS / "notebooks.json").read_bytes())["revised"]
    report = {}
    for board in "acd":
        folder = CAMERAS / (board + "-revised")
        game = Episode(folder, notebook, seconds=60)
        players = {role: agent.UnfamiliarGame() for role in sources}
        recorded, actions = [], []
        for row, packet in zip(game.rows, game.packets, strict=True):
            obs = SimpleNamespace(
                frame=row["frame"], elapsed_s=packet["seconds"], info=game.packets[0]["info"],
                held=packet["held"], last_action=row["previous"], image=game.images[packet["image"]],
                frames=[(t, game.images[k]) for t, k in packet["recent"]],
            )
            commands = {}
            for role, player in players.items():
                sys.modules["falling_blocks"] = modules[role]
                commands[role] = player.decide(obs)
                assert isinstance(player.blocks, modules[role].BlockPlayer)
            chosen = commands["selected"]
            assert all(cmd == chosen for cmd in commands.values()), (board, row["frame"])
            recorded.append((row["tool"], row["params"]))
            actions.append(chosen)
        assert all(player.blocks.on_nested_grid for player in players.values())
        assert len(actions) == 299 and not game.missing
        report[board] = dict(archive=sha256((folder / "game.tar.xz").read_bytes()).hexdigest(),
                             identical=len(actions), original_matches=sum(a == b for a, b in zip(actions, recorded)),
                             commands=sha256(json.dumps(actions, sort_keys=True).encode()).hexdigest())
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for pair in PAIRS:
        for role in pair:
            cli.add_argument(role, type=Path)
    cli.add_argument("--check", action="store_true")
    args = vars(cli.parse_args())
    verify = args.pop("check")
    result = run(args)
    if verify:
        assert result == json.loads((HERE / "nested.json").read_bytes())
    else:
        print(json.dumps(result, indent=2))
