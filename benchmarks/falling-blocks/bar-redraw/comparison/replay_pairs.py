"""Replay every first game through the matching release and its game router."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from replay_games import digest, read, replay, verify_modules


def run(folder, kit, role):
    sys.path[:0] = [str(folder), str(kit)]
    import agent
    import falling_blocks
    import growing_trail

    for module in (agent, falling_blocks, growing_trail):
        assert Path(module.__file__).resolve().parent == folder
    protocol = read(ROOT / "protocol.json")
    package = read(ROOT.parents[1] / protocol[role] / "package.json")
    book = folder.parent / "sdcp-contest.ipynb"
    assert digest(book) == package["notebook"]
    pin = dict(package, falling_blocks=protocol["modules"][role])
    modules = verify_modules(folder, book.read_bytes(), package, pin["falling_blocks"])
    receipts = read(ROOT / "run.json")["artifacts"]
    games = {}
    for case in protocol["boards"]:
        path = ROOT / f"{case}-{role}.tar.xz"
        assert digest(path) == receipts[case]["files"][path.name]
        games[case] = replay(path, agent.Agent(), pin, historical=False)
    return dict(notebook=package["notebook"], modules=len(modules), games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=lambda p: Path(p).resolve())
    cli.add_argument("kit", type=lambda p: Path(p).resolve())
    cli.add_argument("role", choices=("selected", "trial"))
    if not __debug__:
        cli.error("Run with assertions enabled")
    print(json.dumps(run(**vars(cli.parse_args())), indent=2))
