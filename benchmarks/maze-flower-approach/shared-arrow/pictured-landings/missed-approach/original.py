"""Replay a frozen notebook on the original diagnostic camera up to its first different action."""

import json
import sys
from argparse import ArgumentParser
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def replay(folder, installed, kit, package):
    sys.path[:0] = [str(installed), str(kit), str(HERE.parents[1] / "ten-minutes")]
    import agent
    from audit import ledger
    from camera_stream import frames

    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == package["agent"]
    registry = json.loads((kit / "games.json").read_bytes())["games"]["blarglike"]
    info = {k: registry[k] for k in ("controls", "description")}
    info.update(width=1600, height=1000, grid_frames=4, fps=20)
    navigator = agent.DungeonNavigator()
    matched = 0
    with closing(frames(folder / "decisions.zst", ledger(folder))) as pictures:
        for row, jpeg in pictures:
            assert sha256(jpeg).hexdigest() == row["image_sha256"]
            info["remaining_s"] = 120 - row["seconds"]
            obs = SimpleNamespace(
                frame=row["frame"],
                elapsed_s=row["seconds"],
                info=info,
                image=jpeg,
                last_action=row["previous"],
            )
            action = navigator.step(obs)
            if (action.tool, action.params) != (row["tool"], row["params"]):
                return {
                    "agent": package["agent"],
                    "matched_decisions_before_change": matched,
                    "frame": row["frame"],
                    "seconds": row["seconds"],
                    "jpeg": row["image_sha256"],
                    "original": row["params"],
                    "candidate": action.params,
                    "hud": row.get("hud"),
                }
            matched += 1
    return {"agent": package["agent"], "matched_decisions_before_change": matched, "frame": None}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("folder", "package", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    package = args.package.resolve()
    proof = replay(
        args.folder.resolve(),
        package / "installed",
        args.kit.resolve(),
        json.loads((package / "package.json").read_bytes()),
    )
    args.output.write_text(json.dumps(proof, indent=2) + "\n")
    print(proof)
