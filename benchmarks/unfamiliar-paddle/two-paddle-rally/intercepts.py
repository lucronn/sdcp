"""Replay the candidate and recover the actual intercepts used to choose controls."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def trace(source, kit, root):
    sys.path[:0] = [str(source),str(kit),str(HERE.parent)]
    from agent import Agent
    from paddle import RallyPlayer
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    from gga.protocol import Observation

    agent = Agent()
    traces = []
    for turn, _, fields, tools, _ in camera_turns(root,299,Client("localhost").serialize_request):
        row = dict(frame=turn["frame"])
        def observe(frame,event,arg):
            if frame.f_code is RallyPlayer.picture.__code__:
                if event == 'return':
                    v=frame.f_locals
                    recovered=v.get('recovered')
                    if recovered and all(recovered) and v['jpeg']==fields['image']:
                        row['stripes']=[dict(columns=[(y+.5)/v['gray'].height for y in reader.rows],
                                             vertical=(guard.x+.5)/v['gray'].width,
                                             length=guard.width/v['gray'].width)
                                        for reader,guard in zip(v['self'].stripes,recovered)]
                return observe
            if frame.f_code is not RallyPlayer.decide.__code__:
                return None
            if event == "return":
                values = frame.f_locals
                if "target" in values:
                    pic = values["gray"]
                    row.update(side="right" if values["index"] else "left",
                               ball_vertical=(values["b"].x+.5)/pic.width,
                               horizontal=(values["guard"].y+.5)/pic.height,
                               vertical=(values["target"]+.5)/pic.width)
            return observe
        sys.settrace(observe)
        try:
            reply = agent.step(Observation(**fields),tools)
        finally:
            sys.settrace(None)
        assert (reply.tool,reply.params) == (turn["tool"],turn["params"])
        traces.append(row)
    return traces


if __name__ == "__main__":
    source,kit,root,dest = map(Path,sys.argv[1:])
    dest.write_text(json.dumps(trace(source,kit,root),indent=2)+"\n")
