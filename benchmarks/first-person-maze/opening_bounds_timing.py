"""Compare two notebooks' first maze decisions, complete action traces and camera bounds."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter_ns, thread_time_ns

HERE = Path(__file__).resolve().parent


def first_observation(game):
    from gga.protocol import Observation

    packet = json.loads((game / "pictures.json").read_bytes())[0]
    turn = json.loads((game / "turns.jsonl").open().readline())
    info = dict(packet["info"])
    info["remaining_s"] = json.loads((game / "practice.json").read_bytes())["game_s"] - packet["seconds"]
    def picture(key):
        data = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data
    return Observation(image=picture(packet["image"]), elapsed_s=packet["seconds"], info=info,
                       frames=[(s, picture(k)) for s,k in packet["recent"]], held=packet["held"],
                       last_action=turn["previous"], frame=packet["frame"])


def first(source, kit, game):
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent
    obs = first_observation(game)
    player = Agent()
    wall = perf_counter_ns()
    cpu = thread_time_ns()
    chosen = player.step(obs, None)
    cpu = thread_time_ns() - cpu
    wall = perf_counter_ns() - wall
    return {"action": [chosen.tool, chosen.params], "jpeg": sha256(obs.image).hexdigest(),
            "cpu_ms": cpu / 1e6, "wall_ms": wall / 1e6}


def trace(source, kit, game):
    sys.path[:0] = [str(source),str(kit),str(HERE.parent / "moving-lanes/transfer/multiple-frogs")]
    import corridor
    from agent import game_thumbnail
    from replay import replay
    from unittest.mock import patch
    callback = corridor.scene_bounds
    boxes = []
    def measured(image):
        rect = callback(image)
        boxes.append((image.size, sha256(image.tobytes()).hexdigest(), rect))
        return rect
    actions = []
    with patch.object(corridor, "scene_bounds", measured):
        replayed = replay(source, kit, game, choices=actions)
    assert boxes
    packets = json.loads((game / "pictures.json").read_bytes())
    # Sample actual observations across the clock, including result screens when present.
    keys = list(dict.fromkeys(p["image"] for p in packets[::max(1,len(packets)//100)]))
    for key in keys:
        jpeg = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == key
        for width in (144,480):
            measured(game_thumbnail(jpeg,width))
    payload = json.dumps(actions,sort_keys=True,separators=(",",":")).encode()
    return {"decision_sha256":sha256(payload).hexdigest(),"decisions":replayed,"bounds":boxes,
            "extra_thumbnail_checks":2*len(keys)}


def compare(earlier,revised,kit,game):
    roots = {"previous":earlier, "revised":revised}
    def run(root,action):
        args=[sys.executable,__file__,root,root,kit,game,action]
        return json.loads(subprocess.check_output(args))
    old=run(earlier,"--trace")
    new=run(revised,"--trace")
    assert old==new, "A camera boundary or an action differs"
    rows={k:[] for k in roots}
    for pair in range(10):
        order=("previous","revised") if pair%2==0 else ("revised","previous")
        for role in order:
            sample=run(roots[role],"--first")
            rows[role].append(sample)
    assert all((x["action"],x["jpeg"])==(rows["previous"][0]["action"],rows["previous"][0]["jpeg"])
               for values in rows.values() for x in values)
    med={role:median(x["cpu_ms"] for x in group) for role,group in rows.items()}
    med_wall={role:median(x["wall_ms"] for x in group) for role,group in rows.items()}
    reduction=1-med["revised"]/med["previous"]
    return {"camera":game.name,"platform":platform.platform(),"python":platform.python_version(),
            "corridor_source_sha256":{k:sha256((root/"corridor.py").read_bytes()).hexdigest() for k,root in roots.items()},
            "action_trace_sha256":old["decision_sha256"],"controls":old["decisions"],
            "scene_bound_calls":len(old["bounds"])-old["extra_thumbnail_checks"],
            "extra_thumbnail_checks":old["extra_thumbnail_checks"],
            "bounds_sha256":sha256(json.dumps(old["bounds"],separators=(",",":")).encode()).hexdigest(),
            "samples":rows,"median_first_cpu_ms":med,"median_first_wall_ms":med_wall,
            "cpu_reduction_fraction":reduction,"passed":reduction>=.15}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for role in ("earlier","revised","kit","camera"):
        cli.add_argument(role,type=lambda item:Path(item).resolve())
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--first",action="store_true")
    mode.add_argument("--trace",action="store_true")
    a=cli.parse_args()
    if a.first:result=first(a.revised,a.kit,a.camera)
    elif a.trace:result=trace(a.revised,a.kit,a.camera)
    else:result=compare(a.earlier,a.revised,a.kit,a.camera)
    print(json.dumps(result,indent=2))
