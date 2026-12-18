"""Record decisions made by the loaded notebook in its normal inference server."""
import json
import os
from pathlib import Path
import runpy
import sys

project = Path(os.environ["SDCP_TERRAIN_PROJECT"])
sys.path[:0] = [str(project), os.environ["SDCP_TERRAIN_OFFICIAL"]]
from kaggle_evaluation.gga import gga_inference_server as server

original_load = server._load_agent

def stair(pair):
    return pair is not None and pair.board[pair.end] == ">"

with Path("stair.jsonl").open("x", buffering=1) as trace, Path("terrain.jsonl").open("x", buffering=1) as terrain:
    def load(*args, **kwargs):
        agent = original_load(*args, **kwargs)
        original_step = agent.step
        def step(obs, tools):
            before = agent.dungeon.corridor
            reply = original_step(obs, tools)
            after = agent.dungeon.corridor
            action = [reply.tool, reply.params]
            for pair in (before, after) if after is not before else (before,):
                if stair(pair):
                    trace.write(json.dumps(dict(frame=obs.frame, origin=pair.frame, middle=pair.middle,
                        end=pair.end, state=pair.state, arrow=pair.second_key, sent=pair.sent,
                        saw_middle=pair.saw_middle, active=after is pair, action=action)) + "\n")
            observer = agent.dungeon.readings.terrain
            if observer.changes:
                terrain.write(json.dumps(dict(frame=obs.frame, changes=observer.changes, action=action)) + "\n")
            return reply
        agent.step = step
        return agent
    server._load_agent = load
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")
