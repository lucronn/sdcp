"""Replay the supplied practice pictures and record what the notebook remembered at empty ascents."""

from argparse import ArgumentParser
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
TEN = HERE.parents[1] / "maze-flower-approach/shared-arrow/ten-minutes"


def reserves(memory):
    return [
        {
            "floor": floor,
            "opening": sha256(board.encode()).hexdigest(),
            "charge": charge,
        }
        for (floor, board), charge in sorted(memory.reserves.targets.items())
    ]


def replay(folder, package, kit):
    sys.path[:0] = [str(package / "installed"), str(kit), str(TEN)]
    import agent
    from audit import ledger
    from camera_stream import frames

    pin = json.loads((package / "package.json").read_bytes())
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == pin["agent"]
    audit = json.loads((folder / "audit.json").read_bytes())
    seconds = json.loads((folder / "practice.json").read_bytes())["minutes"] * 60
    assert audit["clock_complete"] and audit["clean_inputs"]
    game = json.loads((kit / "games.json").read_bytes())["games"]["blarglike"]
    info = {k: game[k] for k in ("description", "controls")}
    info.update(width=1600, height=1000, grid_frames=4, fps=20)
    nav = agent.DungeonNavigator()
    previous = deque(maxlen=2)
    events = []
    actions = 0
    for row, jpeg in frames(folder / "decisions.zst", ledger(folder)):
        frame = row["frame"]
        info["remaining_s"] = seconds - row["seconds"]
        obs = SimpleNamespace(
            frame=frame,
            elapsed_s=row["seconds"],
            info=info,
            image=jpeg,
            last_action=row["previous"],
        )
        action = nav.step(obs)
        if (action.tool, action.params) != (row["tool"], row["params"]):
            raise ValueError(f"Replay forked from the actual camera at frame {frame}")
        actions += 1
        board, hud = nav.last_scene or ("", {})
        snapshot = {
            "frame": frame,
            "seconds": row["seconds"],
            "jpeg": row["image_sha256"],
            "hud": hud,
            "action": [action.tool, action.params],
            "previous": row["previous"],
        }
        for token, label in (("@", "player"), (">", "stairs")):
            snapshot[label] = board.index(token) if board.count(token) == 1 else None
        snapshot["batteries"] = [i for i, symbol in enumerate(board) if symbol == "b"]
        if hud.get("battery") in (0, 1):
            snapshot["reserves"] = reserves(nav.room_memory)
        if events and frame == events[-1]["arrival"]["frame"] + 4:
            events[-1]["next"] = snapshot
        if previous:
            last = previous[-1]["hud"]
            if (
                last.get("battery") == 1
                and hud.get("battery") == 0
                and hud.get("floor") == last.get("floor", -2) + 1
            ):
                events.append({"before": list(previous), "arrival": snapshot})
        previous.append(snapshot)
    assert actions == audit["matched_actions"] == audit["decision_slots"]
    return {
        "agent": pin["agent"],
        "notebook": pin["notebook"],
        "camera": audit["notebook"],
        "actions_reproduced": actions,
        "empty_ascents": events,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for path in ("folder", "package", "kit", "output"):
        cli.add_argument(path, type=Path)
    args = cli.parse_args()
    result = replay(args.folder.resolve(), args.package.resolve(), args.kit.resolve())
    args.output.write_text(json.dumps(result, indent=2) + "\n")
