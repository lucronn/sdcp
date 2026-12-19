"""Record forecast values alongside the existing passive practice observer."""

import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-battery-pairs"))
import record


def serve():
    project = Path(os.environ["PAIR_PROJECT"])
    sys.path[:0] = [str(project), os.environ["PAIR_OFFICIAL"]]
    from kaggle_evaluation.gga import gga_inference_server as server

    original_load = server._load_agent
    log = Path(os.environ["PAIR_EVENTS"])

    def load(*args, **kwargs):
        agent = original_load(*args, **kwargs)
        policy = type(agent.dungeon.room_memory.pairs)
        route = policy.route

        def observe(memory, cells, player, stairs, charge, proposed):
            before = memory.targets
            result = route(memory, cells, player, stairs, charge, proposed)
            if memory.offer or before:
                prior = memory.history.get(memory.offer)
                row = dict(
                    frame=memory.current.frame,
                    floor=memory.current.floor,
                    player=player,
                    charge=charge,
                    food=memory.current.food,
                    proposed=proposed,
                    result=result,
                    before=before,
                    targets=memory.targets,
                    witness=[prior.start_frame, prior.exit_frame] if prior else None,
                    transfer=prior._asdict() if prior else None,
                    forecast=prior.exit_charge(charge) if prior else None,
                )
                with log.open("a") as f:
                    print(json.dumps(row, separators=(",", ":")), file=f)
            return result

        policy.route = observe
        return agent

    server._load_agent = load
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        serve()
    else:
        # Use the existing observer and launch this file in the notebook process.
        record.__file__ = __file__
        record.main()
