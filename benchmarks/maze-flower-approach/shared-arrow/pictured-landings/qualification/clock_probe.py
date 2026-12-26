"""Replay one release on its own original camera and swap only the time left at the detour."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

from native import HERE, PINS, TEN_MINUTES, read, save


def probe(role, folder, installed, kit):
    sys.path[:0] = [str(installed), str(kit), str(TEN_MINUTES)]
    from audit import ledger
    from camera_stream import frames
    import agent

    sys.path.insert(0, str(TEN_MINUTES.parent))
    from replay import replay_decisions

    identity = sha256((installed / "agent.py").read_bytes()).hexdigest()
    assert identity == read(HERE / "native-runs.json")["oct19"][role]["agent"]
    proof = read(HERE / "floor-detour.json")["players"]
    goal = proof[role]["branch"][0]
    clocks = {k: 120 - p["branch"][0]["seconds"] for k, p in proof.items()}
    original = agent.deadline_stair_step
    result = {}

    def traced(info, cells, player, stairs, hud, proposed):
        choices = {}
        for source, remaining in clocks.items():
            calls = {}

            def record(frame, event, value):
                if event == "return" and frame.f_code is agent.affordable_flower_exit.__code__:
                    calls["flower_and_exit_fit"] = value

            before = sys.getprofile()
            sys.setprofile(record)
            try:
                action = original(
                    dict(info, remaining_s=remaining), cells, player, stairs, hud, proposed
                )
            finally:
                sys.setprofile(before)
            choices[source] = {"remaining_s": round(remaining, 3), "key": action, **calls}
        result.update(
            {
                "proposed": proposed,
                "clock_from": choices,
                "jpeg": goal["jpeg"],
                "position": player,
                "stairs": stairs,
                "flowers": [i for i, tile in enumerate(cells) if tile == "f"],
            }
        )
        return original(info, cells, player, stairs, hud, proposed)

    def pictures():
        for row, jpeg in frames(folder / "decisions.zst", ledger(folder)):
            if row["frame"] == goal["frame"]:
                assert sha256(jpeg).hexdigest() == goal["jpeg"]
                agent.deadline_stair_step = traced
            try:
                yield row, jpeg
            finally:
                agent.deadline_stair_step = original

    registry = read(kit / "games.json")["games"]["blarglike"]
    replay = replay_decisions(pictures(), registry, 120)
    assert result["clock_from"][role]["key"] == goal["key"]
    return {"matched_actions": replay["matched_turns"], "agent": identity, **result}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("role", choices=PINS)
    for item in ("folder", "installed", "kit", "output"):
        cli.add_argument(item, type=Path)
    args = cli.parse_args()
    save(
        args.output,
        probe(args.role, args.folder.resolve(), args.installed.resolve(), args.kit.resolve()),
    )
