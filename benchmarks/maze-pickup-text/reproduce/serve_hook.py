"""Record actual terrain corrections made inside the loaded competition participant."""
import json
import os
from pathlib import Path
import runpy
import sys

project = Path(os.environ["SDCP_TERRAIN_PROJECT"])
sys.path[:0] = [str(project), os.environ["SDCP_TERRAIN_OFFICIAL"]]
from kaggle_evaluation.gga import gga_inference_server as server

load_agent = server._load_agent
with Path("terrain.jsonl").open("x", buffering=1) as trace:
    def load(*args, **kwargs):
        agent = load_agent(*args, **kwargs)
        previous = agent.step

        def step(obs, tools):
            reply = previous(obs, tools)
            state = getattr(agent.dungeon.readings, "terrain", None)
            if state is not None and state.changes:
                trace.write(json.dumps(dict(frame=obs.frame, changes=state.changes, action=[reply.tool, reply.params])) + "\n")
            return reply

        agent.step = step
        return agent

    server._load_agent = load
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")
