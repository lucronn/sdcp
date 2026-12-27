"""Count opportunities in four earlier ledgers without changing the recorded game."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from route_check import check_route

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "return-intercept"))
from fresh import load_case, read


def count(agent, rows):
    skipped = 0
    groups = {"unique": [], "ties": []}
    for row, wait, next_turn in zip(rows, rows[1:], rows[2:]):
        board = row.get("maze_tiles")
        if not board or "@" not in board or not row.get("hud") or row["key"] not in agent.DUNGEON_KEYS:
            continue
        if wait["tool"] != "skip" or wait.get("maze_tiles") != board or wait.get("hud") != row["hud"]:
            continue
        skipped += 1
        hud = row["hud"]
        info = dict(fps=20, grid_frames=4, width=1600, height=1000, remaining_s=240-row["seconds"])
        obs = SimpleNamespace(info=info, frame=row["frame"], elapsed_s=row["seconds"])
        player = board.index("@")
        state = hud["floor"], player, hud["nutrients"], hud["battery"]
        pair = agent.dungeon_flower_pair(obs, board, state, row["key"])
        if pair:
            proof = check_route(board, player, pair.middle, pair.end, pair.flower)
            group = "ties" if proof["tied_cases"] else "unique"
            groups[group].append(next_turn["key"] == pair.second_key)
    return dict(unchanged_waits=skipped, **{key: dict(routes=len(values), same_next_arrow=sum(values))
                                          for key, values in groups.items()})


def inspect(kit, installed, cache):
    sys.path[:0] = [str(installed), str(kit)]
    import agent
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == read(HERE / "package.json")["agent"]
    old = HERE.parent / "harvest-step"
    plan = read(old / "series.json")
    index = read(old / "series-archives.json")
    results = {}
    for case in plan["days"]:
        rows, _, _, pin, _ = load_case(case, "trial", plan, index, cache, study=old)
        assert pin["agent"] == read(HERE / "../../falling-blocks/first-shift/package.json")["agent"]
        results[case] = count(agent, rows)
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("kit", "installed", "cache"):
        cli.add_argument(arg, type=lambda s: Path(s).resolve())
    if not __debug__:
        cli.error("Use Python with checks enabled")
    print(json.dumps(inspect(**vars(cli.parse_args())), indent=2))
