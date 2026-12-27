"""Compare the two recorded time budgets on the same late decision picture."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from trace_departure import HERE, read
from fresh import load_case
from repeat import pictures
from series import HERE as FLOWER_RETURN

sys.path.insert(0, str(FLOWER_RETURN))
from clock_probe import replay_choice


def probe(case, side, installed, kit, cache):
    plan = read(HERE / "series.json")
    index = read(HERE / "series-archives.json")
    board = read(HERE / "series-results.json")["boards"][case]
    match = board["same_picture_choice"]
    if not match:
        raise ValueError("This pair had no unique shared picture with different keys")
    role = "parent" if side == "selected" else "trial"
    cache.mkdir(exist_ok=True, parents=True)
    rows, _, card, package, name = load_case(case, role, plan, index, cache, study=HERE)
    assert card == board[side]
    sys.path[:0] = [str(installed), str(kit)]
    import agent
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == package["agent"]
    stream = pictures(name, index, cache, rows)
    return replay_choice(agent, kit, plan["seconds"], match, side, stream)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case")
    cli.add_argument("side", choices=("selected", "trial"))
    for name in ("installed", "kit", "cache"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    if not __debug__:
        cli.error("Run with assertions enabled")
    print(json.dumps(probe(**vars(cli.parse_args())), indent=2))
