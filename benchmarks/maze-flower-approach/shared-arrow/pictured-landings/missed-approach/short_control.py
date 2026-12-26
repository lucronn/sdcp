"""Run or replay a 14-second positive control with either frozen contest notebook."""

import json
import sys
from argparse import ArgumentParser
from datetime import date
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "ten-minutes"))
from audit import audit, ledger
from camera_stream import frames

sys.path.insert(0, str(HERE.parent / "qualification"))
from opening_evidence import opening_after_first_arrow

DAY = "2033-10-20"
SECONDS = 14


def trace(folder, package, kit):
    sys.path[:0] = [str(package / "installed"), str(kit)]
    import agent
    from dungeon_movement import pictured_hud

    rows = ledger(folder)
    camera = json.loads((folder / "practice.json").read_bytes())
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == camera["source_sha256"]
    registry = json.loads((kit / "games.json").read_bytes())["games"]["blarglike"]
    info = {k: registry[k] for k in ("controls", "description")}
    info.update(width=1600, height=1000, fps=20, grid_frames=4)
    nav = agent.DungeonNavigator()
    original = agent.affordable_flower_exit
    events = []
    pictures = []

    def inspect(cells, passages, player, stairs, proposed, charge, budget, grid, *args):
        allowed = original(cells, passages, player, stairs, proposed, charge, budget, grid, *args)
        if allowed:
            events.append(
                {
                    "frame": row["frame"],
                    "seconds": row["seconds"],
                    "key": proposed,
                    "player": player,
                    "stairs": stairs,
                    "flowers": [i for i, c in enumerate(cells) if c == "f"],
                    "pictured_terrain": "?" not in cells,
                    "remaining": round(budget / 20, 3),
                    "jpeg": row["image_sha256"],
                }
            )
        return allowed

    with patch.object(agent, "affordable_flower_exit", inspect):
        for row, jpeg in frames(folder / "decisions.zst", rows):
            info["remaining_s"] = SECONDS - row["seconds"]
            obs = SimpleNamespace(
                frame=row["frame"],
                elapsed_s=row["seconds"],
                info=info,
                image=jpeg,
                last_action=row["previous"],
            )
            actual = nav.step(obs)
            assert (actual.tool, actual.params) == (row["tool"], row["params"])
            if row["seconds"] >= SECONDS - 5 and row.get("hud"):
                cells, _ = agent.dungeon_scene(jpeg)
                assert row["hud"] == pictured_hud(jpeg)
                if cells.count("@") == cells.count(">") == 1:
                    pictures.append(
                        dict(
                            frame=row["frame"],
                            seconds=row["seconds"],
                            jpeg=row["image_sha256"],
                            player=cells.index("@"),
                            stairs=cells.index(">"),
                            flowers=[i for i, c in enumerate(cells) if c == "f"],
                            key=row.get("key"),
                            **row["hud"],
                        )
                    )
    return {
        "archive_notebook": camera["notebook_sha256"],
        "matched_decisions": len(rows),
        "allowed_approaches": events,
        "pictures": pictures,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("play", "audit", "trace"))
    cli.add_argument("role", choices=("parent", "trial"))
    for name in ("package", "kit", "root"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    package, kit, root = (v.resolve() for v in (a.package, a.kit, a.root))
    folder = root / "games" / a.role
    pins = json.loads((HERE / ("release.json" if a.role == "parent" else "candidate.json")).read_bytes())
    if a.operation == "play":
        from play import play

        folder.parent.mkdir(parents=True, exist_ok=True)
        play(
            a.role, package, kit, folder, pins=pins, board_date=date.fromisoformat(DAY), seconds=SECONDS
        )
    elif a.operation == "audit":
        audit(
            a.role,
            package / "installed",
            kit,
            folder,
            root / "records" / a.role,
            expected_seconds=SECONDS,
            day=DAY,
            pins=pins,
            opening_reader=opening_after_first_arrow,
        )
    else:
        output = trace(folder, package, kit)
        (root / (a.role + "-trace.json")).write_text(json.dumps(output, indent=2) + "\n")
