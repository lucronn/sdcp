import json, sys, tarfile
from pathlib import Path

runtime, sdk, pack = map(Path, sys.argv[1:])
sys.path[:0] = [str(runtime), str(sdk)]
import agent
from gga import protocol
from kaggle_evaluation.gga.gga_inference_server import _reconstruct_observation

with tarfile.open(pack) as ar:
    raw = {m.name: ar.extractfile(m).read() for m in ar}
track = json.loads(raw["pictures.json"])
refs = list(map(json.loads, raw["turns.jsonl"].splitlines()))
p = agent.Agent()
tools = protocol.tools(800, 600)
meta = track[0]["info"]
duration = json.loads(raw["practice.json"])["game_s"]
result = []


def tracer(f, ev, value):
    if f.f_code is agent.Runner.decide.__code__:
        if ev == "return":
            state = f.f_locals
            runner = state["self"]
            result.append(
                {
                    "frame": frame,
                    "output": value[0],
                    "line": f.f_lineno,
                    "speed": runner.speed,
                    **{
                        k: state.get(k)
                        for k in (
                            "candidates",
                            "actors",
                            "contact",
                            "crossing",
                            "lead",
                            "wait",
                            "near_ground",
                            "floor",
                            "boxes",
                        )
                    },
                }
            )
        return tracer


for snap, turn in zip(track, refs, strict=True):
    frame = turn["frame"]
    jpg = lambda h: raw["pictures/" + h + ".jpg"]
    obs = _reconstruct_observation(
        dict(
            image=jpg(snap["image"]),
            frame=frame,
            elapsed_s=turn["seconds"],
            frames=[(t, jpg(h)) for t, h in snap["recent"]],
            held=snap["held"],
            last_action=turn["previous"],
            info=dict(meta, remaining_s=duration - turn["seconds"]),
        )
    )
    if frame >= 700 and frame <= 800:
        sys.settrace(tracer)
    action = p.step(obs, tools)
    sys.settrace(None)
    assert [action.tool, action.params] == [turn["tool"], turn["params"]], (
        frame,
        action,
        turn,
    )
print(json.dumps(result, indent=1))
