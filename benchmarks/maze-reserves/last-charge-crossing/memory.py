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


def replay(folder, package, kit, *, compare=False, retries=False):
    sys.path[:0] = [str(package / "installed"), str(kit), str(TEN)]
    import agent
    from audit import ledger
    from camera_stream import frames

    manifest = package / "package.json"
    if not manifest.is_file():
        manifest = package / "stage.json"
    pin = json.loads(manifest.read_bytes())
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
    recalled = []
    returns = []
    last_visit = None
    first_difference = None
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
            if not compare:
                raise ValueError(
                    f"Replay forked from the actual camera at frame {frame}"
                )
            first_difference = {
                "frame": frame,
                "seconds": row["seconds"],
                "jpeg": row["image_sha256"],
                "hud": row.get("hud"),
                "recorded": [row["tool"], row["params"]],
                "replayed": [action.tool, action.params],
            }
            break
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
        if retries:
            snapshot["recorded_relay_ms"] = row["relay_ms"]
        for token, label in (("@", "player"), (">", "stairs")):
            snapshot[label] = board.index(token) if board.count(token) == 1 else None
        snapshot["batteries"] = [i for i, symbol in enumerate(board) if symbol == "b"]
        if hud.get("battery") in (0, 1):
            snapshot["reserves"] = reserves(nav.room_memory)
        visit = nav.room_memory.visit
        if retries and events and visit is not None and last_visit is not visit:
            floor, opening = nav.room_memory.reserves.opening_key(visit[0])
            reserve = nav.room_memory.reserves.target
            if reserve is not None:
                recalled.append(
                    dict(
                        frame=frame,
                        seconds=row["seconds"],
                        floor=floor,
                        target=reserve,
                        opening=sha256(opening.encode()).hexdigest(),
                        entry_battery=hud.get("battery"),
                        jpeg=row["image_sha256"],
                    )
                )
        last_visit = visit
        if events and frame == events[-1]["arrival"]["frame"] + 4:
            events[-1]["next"] = snapshot
        if previous:
            last = previous[-1]["hud"]
            if (
                retries
                and hud.get("floor") == last.get("floor", -2) + 1
                and any(
                    e["arrival"]["hud"]["floor"] == hud.get("floor") for e in events
                )
            ):
                attempt = next(
                    (
                        a["ordinal"]
                        for a in reversed(audit["attempts"])
                        if a["opening"] and a["opening"]["frame"] <= frame
                    ),
                    None,
                )
                returns.append({"attempt": attempt, **snapshot})
            if (
                last.get("battery") == 1
                and hud.get("battery") == 0
                and hud.get("floor") == last.get("floor", -2) + 1
            ):
                events.append({"before": list(previous), "arrival": snapshot})
        previous.append(snapshot)
    if first_difference is None:
        assert actions == audit["matched_actions"] == audit["decision_slots"]
    result = {
        "agent": pin["agent"],
        "notebook": pin["notebook"],
        "camera": audit["notebook"],
        "actions_reproduced": actions,
        "empty_ascents": events,
    }
    if retries:
        result["recalled_reserves_after_empty_ascent"] = recalled
        result["returns_to_a_previous_empty_floor"] = returns
    if compare:
        result["first_difference"] = first_difference
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for path in ("folder", "package", "kit", "output"):
        cli.add_argument(path, type=Path)
    cli.add_argument(
        "--compare",
        action="store_true",
        help="Stop at the first different move on another notebook's camera",
    )
    cli.add_argument(
        "--retries",
        action="store_true",
        help="Track revisited rooms with a remembered charge",
    )
    args = cli.parse_args()
    result = replay(
        args.folder.resolve(),
        args.package.resolve(),
        args.kit.resolve(),
        compare=args.compare,
        retries=args.retries,
    )
    args.output.write_text(json.dumps(result, indent=2) + "\n")
