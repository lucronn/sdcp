"""Reproduce maze decisions and report reserve lookups on the recorded game camera."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "visible-charge"))
from outcomes import frames, ledger, read


def inspect(game, package, seconds, *, stop_at_difference=False):
    sys.path[:0] = [str(package / "installed"), str(package / "kit")]
    import agent

    player = agent.Agent()
    rules = read(package / "kit/games.json")["games"]["blarglike"]
    info = {key: rules[key] for key in ("controls", "description")}
    info.update(width=1600, height=1000, fps=20, grid_frames=4)
    entries, taught = [], []
    enter, deplete = agent.MazeReserves.enter, agent.MazeReserves.deplete

    def identity(opening):
        floor, board = agent.MazeReserves.opening_key(opening)
        return {"floor": floor, "terrain": sha256(board.encode()).hexdigest()}

    def on_enter(memory, opening):
        enter(memory, opening)
        entries.append(dict(**identity(opening), frame=row["frame"], target=memory.target))

    def on_deplete(memory, opening, **options):
        deplete(memory, opening, **options)
        taught.append(dict(**identity(opening), frame=row["frame"], target=memory.targets[memory.opening_key(opening)],
                           additional=options.get("crossings") == ()))

    matched = 0
    first = None
    with patch.object(agent.MazeReserves, "enter", on_enter), patch.object(agent.MazeReserves, "deplete", on_deplete):
        for row, jpeg in frames(game / "decisions.zst", ledger(game)):
            info["remaining_s"] = seconds - row["seconds"]
            obs = SimpleNamespace(frame=row["frame"], elapsed_s=row["seconds"], image=jpeg, info=info,
                                  last_action=row["previous"], held={"keys": [], "buttons": []})
            action = player.step(obs, [])
            if (action.tool, action.params) != (row["tool"], row["params"]):
                if not stop_at_difference:
                    raise ValueError(f"Different control at frame {row['frame']}")
                first = dict(frame=row["frame"], seconds=row["seconds"], jpeg=row["image_sha256"],
                             actual=[row["tool"], row["params"]], proposed=[action.tool, action.params])
                break
            matched += 1
    return dict(matched=matched, first_difference=first, entries=entries, taught=taught)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("package", type=Path)
    cli.add_argument("seconds", type=int)
    cli.add_argument("--stop-at-difference", action="store_true")
    args = cli.parse_args()
    print(json.dumps(inspect(args.game, args.package, args.seconds, stop_at_difference=args.stop_at_difference), indent=2))
