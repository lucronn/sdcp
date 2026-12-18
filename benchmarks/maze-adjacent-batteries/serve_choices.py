"""Record the ordinary candidate's alternate arrows before the normal reserve guard."""
import json
import os
from pathlib import Path
import runpy
import sys

project = Path(os.environ["SDCP_MAZE_PRACTICE_PROJECT"])
sys.path[:0] = [str(project), os.environ["SDCP_MAZE_OFFICIAL"]]
from kaggle_evaluation.gga import gga_inference_server as server

original_load = server._load_agent
with Path("battery-choices.jsonl").open("x", buffering=1) as log:
    def load(*args, **kwargs):
        instance = original_load(*args, **kwargs)
        module = sys.modules[type(instance).__module__]
        original = getattr(module, "adjacent_charge_choice", None)
        if original is not None:
            def record(cells, player, stairs, hud, key, obs):
                result = original(cells, player, stairs, hud, key, obs)
                if result != key:
                    entry = dict(frame=obs.frame, seconds=obs.elapsed_s, original=key, trial=result,
                                 player=player, stairs=stairs, hud=hud)
                    log.write(json.dumps(entry, separators=(",", ":")) + "\n")
                return result
            module.adjacent_charge_choice = record
        return instance

    server._load_agent = load
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")
