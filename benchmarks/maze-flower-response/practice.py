"""Retain the real inputs and outputs of the ordinary frozen contest participant."""

import json
import os
from datetime import date
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-flower-arrivals"))
from play import main


def serve():
    project = Path(os.environ["FLOWER_PROJECT"])
    sys.path[:0] = [str(project), os.environ["FLOWER_OFFICIAL"]]
    from kaggle_evaluation.gga import gga_inference_server as server

    load = server._load_agent
    log = Path(os.environ["FLOWER_EVENTS"])

    def write(path, row):
        with path.open("a") as stream:
            print(json.dumps(row, separators=(",", ":")), file=stream)

    def observe_agent(*args, **kwargs):
        agent = load(*args, **kwargs)
        navigator = type(agent.dungeon)
        room = type(agent.dungeon.room_memory)
        responses = getattr(agent.dungeon.room_memory, "responses", None)
        step, observe = navigator.step, room.observe
        if responses is not None:
            record = type(responses).record_response
        reading = None

        def witnessed(memory, source, context, after):
            result = record(memory, source, context, after)
            signature, _ = memory.signature(context, source.issued)
            direction, visits = memory.history.get(signature, (None, {}))
            if direction is not None and visits.get(source.visit) == source.frame:
                write(log, dict(kind="sample", frame=source.frame, visit=source.visit,
                                source_arrow=source.issued, observed_frame=after.frame))
            return result

        def observed(memory, cells, hud, obs, base, visible):
            nonlocal reading
            result = observe(memory, cells, hud, obs, base, visible)
            reading = dict(cells="".join(cells), hud=dict(hud) if hud else {},
                           visible=visible, reserve=memory.reserves.target)
            return result

        def decided(pilot, obs, **kwargs):
            nonlocal reading
            reading = None
            action = step(pilot, obs, **kwargs)
            info = {k: obs.info[k] for k in ("width", "height", "fps", "grid_frames", "remaining_s") if k in obs.info}
            if reading is None:
                info.update({k:obs.info[k] for k in ("description", "controls") if k in obs.info})
            row = dict(frame=obs.frame, elapsed_s=obs.elapsed_s, info=info, resolved=reading,
                       require_match=kwargs.get("require_match", False),
                       tool=action.tool if action else None, params=action.params if action else None)
            write(log.parent / "navigator.jsonl", row)
            offer = getattr(getattr(pilot.room_memory, "responses", None), "last_offer", None)
            if offer and offer["frame"] == obs.frame:
                write(log, dict(kind="choice", **offer, issued=row["params"], tool=row["tool"]))
            return action

        navigator.step, room.observe = decided, observed
        if responses is not None:
            type(responses).record_response = witnessed
        return agent

    server._load_agent = observe_agent
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")


def first_control():
    project, official, notebook, output = (Path(p).resolve() for p in sys.argv[1:5])
    sys.path[:0] = [str(project), str(official)]
    import practice_notebook as practice
    os.environ.update(FLOWER_PROJECT=str(project), FLOWER_OFFICIAL=str(official),
                      FLOWER_EVENTS=str(output / "arrivals.jsonl"))
    practice.__file__ = __file__
    args = SimpleNamespace(notebook=notebook, output=output, games="blarglike", minutes=10,
                           practice_date=date.fromisoformat(sys.argv[6]), hash_frames=True,
                           maze_motion=True, reuse_tool_catalog=True)
    practice.practice(args, official)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        serve()
    elif sys.argv[5] == "-":
        first_control()
    else:
        main(__file__)
