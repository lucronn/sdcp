"""Replay frozen decision history up to each independent one-step counterfactual."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
TEN = HERE.parents[1] / "maze-flower-approach/shared-arrow/ten-minutes"
TARGETS = {
    1768: (
        "7e05053de54816fb2383eb71fea9396dc55515a343695b1e4b38c887c2428400",
        "ArrowLeft",
    ),
    3832: (
        "2ca8a0b66a2cd427b501341d3b49ac8aeb0f9c99dbc0c5cfa148a28b3dba2ac0",
        "ArrowRight",
    ),
}


def replay(camera, package, kit):
    sys.path[:0] = [str(package / "installed"), str(kit), str(TEN)]
    import agent
    from audit import ledger
    from camera_stream import frames

    read = lambda f: json.loads(f.read_bytes())
    build = read(HERE / "builds.json")["trial"]
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == build["agent"]
    actual = read(camera / "audit.json")
    assert actual["clock_complete"] and actual["clean_inputs"]
    assert actual["notebook"] == read(HERE / "release.json")["notebook"]
    game = read(kit / "games.json")["games"]["blarglike"]
    info = {k: game[k] for k in ("description", "controls")}
    info.update(width=1600, height=1000, grid_frames=4, fps=20)
    navs = {frame: agent.DungeonNavigator() for frame in TARGETS}
    live = agent.DungeonNavigator()
    records, first = [], None
    for row, jpeg in frames(camera / "decisions.zst", ledger(camera)):
        frame = row["frame"]
        info["remaining_s"] = 240 - row["seconds"]
        obs = SimpleNamespace(
            frame=frame,
            elapsed_s=row["seconds"],
            info=info,
            image=jpeg,
            last_action=row["previous"],
        )
        original = (row["tool"], row["params"])
        if first is None:
            action = live.step(obs)
            if (action.tool, action.params) != original:
                first = dict(
                    frame=frame,
                    seconds=obs.elapsed_s,
                    image=row["image_sha256"],
                    previous=original,
                    revised=(action.tool, action.params),
                )
        for target, nav in list(navs.items()):
            if frame < target:
                with patch.object(agent, "pictured_battery_step", return_value=None):
                    action = nav.step(obs)
                assert (action.tool, action.params) == original
                continue
            expected, key = TARGETS[target]
            assert frame == target and row["image_sha256"] == expected
            action = nav.step(obs)
            cells, hud = nav.last_scene
            assert (
                hud == row["hud"]
                and action.tool == "press_key"
                and action.params == {"key": key}
            )
            state, dest, _ = nav.pending_move
            assert (
                cells[dest] == "b" and cells[state[1]] == "@" and nav.corridor is None
            )
            records.append(
                dict(
                    frame=frame,
                    seconds=obs.elapsed_s,
                    jpeg=expected,
                    hud=hud,
                    matched_prefix=(frame // 4) - 1,
                    previous=original,
                    revised=(action.tool, action.params),
                    player=state[1],
                    battery_tile=dest,
                    preceding_receipt=obs.last_action,
                )
            )
            del navs[target]
        if not navs:
            break
    assert len(records) == len(TARGETS) and first
    return dict(
        previous=actual["notebook"],
        revised=build["notebook"],
        first_unrestricted_difference=first,
        independent_decisions=records,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("camera", "package", "kit", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    evidence = replay(args.camera.resolve(), args.package.resolve(), args.kit.resolve())
    args.output.write_text(json.dumps(evidence, indent=2) + "\n")
