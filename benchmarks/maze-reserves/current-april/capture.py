"""Replay the current April notebook and retain the five frames around the floor-eight turn."""

import argparse
import json
import os
import runpy
import sys
from datetime import date
from functools import wraps
from pathlib import Path

FRAMES = {3708, 3712, 3716, 3824, 3984}
WATCH_FRAMES = FRAMES | {1220, 1396, 3456}


def serve():
    project = Path(os.environ["SDCP_APRIL_PROJECT"])
    sys.path[:0] = [str(project), os.environ["SDCP_APRIL_KIT"]]
    from kaggle_evaluation.gga import gga_inference_server as server

    original_loader = server._load_agent

    def load(*args, **kwargs):
        agent = original_loader(*args, **kwargs)
        step = agent.step
        memory = agent.dungeon.room_memory.reserves
        cls = type(memory)
        route = cls.route
        calls = None

        @wraps(route)
        def observed(instance, cells, player, stairs, charge, proposed, headings):
            result = route(instance, cells, player, stairs, charge, proposed, headings)
            if calls is not None:
                calls.append(
                    {
                        "target": instance.target,
                        "proposed": proposed,
                        "result": result,
                        "charge": charge,
                        "player": player,
                        "stairs": stairs,
                    }
                )
            return result

        cls.route = observed
        path = Path(os.environ["SDCP_APRIL_POLICY"])

        def watched(obs, tools):
            nonlocal calls
            if obs.frame not in WATCH_FRAMES:
                return step(obs, tools)
            calls = []
            target = agent.dungeon.room_memory.reserves.target
            corridor = agent.dungeon.corridor is not None
            action = step(obs, tools)
            current = agent.dungeon.room_memory.reserves
            with path.open("a") as output:
                print(
                    json.dumps(
                        {
                            "frame": obs.frame,
                            "before_target": target,
                            "after_target": current.target,
                            "remembered_openings": len(current.targets),
                            "active_corridor_before": corridor,
                            "route_calls": calls,
                            "tool": action.tool,
                            "params": action.params,
                        }
                    ),
                    file=output,
                )
            calls = None
            return action

        agent.step = watched
        return agent

    server._load_agent = load
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")


def main():
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        serve()
        return
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "official", "notebook", "output"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    sys.path[:0] = [str(args.project), str(args.official)]
    import practice_notebook as practice

    practice.__file__ = __file__
    os.environ.update(
        SDCP_APRIL_PROJECT=str(args.project),
        SDCP_APRIL_KIT=str(args.official),
        SDCP_APRIL_POLICY=str(args.output / "route-policy.jsonl"),
    )

    record = practice.Observations.record

    @wraps(record)
    def capture(observer, log, packet, reply, elapsed_ms):
        if packet["frame"] in FRAMES:
            (observer.folder / (f"route-{packet['frame']}.jpg")).write_bytes(
                packet["image"]
            )
        return record(observer, log, packet, reply, elapsed_ms)

    practice.Observations.record = capture
    args.games = "blarglike"
    args.practice_date = date(2026, 4, 17)
    args.minutes = 200 / 60
    args.hash_frames = args.maze_motion = args.reuse_tool_catalog = True
    practice.practice(args, args.official)


if __name__ == "__main__":
    main()
