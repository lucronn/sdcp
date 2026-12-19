"""Compare complete participant decisions on the original dated opening pictures."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from time import perf_counter_ns, thread_time_ns
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def load_tape():
    turns = json.loads(gzip.decompress((HERE / "openings.json.gz").read_bytes()))
    images = {}
    with tarfile.open(HERE / "opening-pictures.tar.gz") as archive:
        for member in archive:
            raw = archive.extractfile(member).read()
            digest = sha256(raw).hexdigest()
            assert member.name == digest + ".jpg" and digest not in images
            images[digest] = raw
    return turns, images


def handout(game, row, jpeg, fields):
    info = dict(fields, fps=row["fps"], grid_frames=row["grid_frames"], remaining_s=game["duration"]-row["seconds"])
    return SimpleNamespace(image=jpeg, frame=row["frame"], elapsed_s=row["seconds"], last_action=row["previous"], info=info)


def worker(role, runtime, official, catalog):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256((runtime/"agent.py").read_bytes()).hexdigest() == ids[role+"_agent"]
    sys.path[:0] = [str(runtime), str(official)]
    import agent
    from kaggle_evaluation.gga.gga_inference_server import _reconstruct_tools
    source = json.loads(catalog.read_bytes())
    fields = source["info"]
    brief = json.loads((official / "games.json").read_bytes())["games"]["blarglike"]
    assert all(fields[k] == brief[k] for k in ("description", "controls"))
    tools = _reconstruct_tools(source["tools"])
    games, pictures = load_tape()
    outcome = {}
    for name, game in games.items():
        entrant = agent.Agent()
        rows = []
        for turn in game["turns"]:
            jpg = pictures[turn["image_sha256"]]
            obs = handout(game, turn, jpg, fields)
            before = entrant.dungeon.last_scene
            wall = perf_counter_ns()
            cpu = thread_time_ns()
            act = entrant.step(obs,tools)
            elapsed_cpu = thread_time_ns() - cpu
            elapsed_wall = perf_counter_ns() - wall
            assert (act.tool,act.params) == (turn["tool"],turn["params"]), (role,name,turn["frame"],act)
            scene = entrant.dungeon.last_scene
            nav = entrant.dungeon
            rows.append(dict(frame=turn["frame"], cpu=elapsed_cpu, wall=elapsed_wall,
                             tool=act.tool, params=act.params, scene_measured=scene is not before,
                             room_frame=nav.room_memory.frame, cadence=nav.room_memory.cadence))
        outcome[name]=rows
    return outcome


def compare(host, selected, trial, official, catalog, output):
    pairs = []
    for index in range(5):
        pair={}
        order = ("parent","candidate") if index%2==0 else ("candidate","parent")
        for role in order:
            runtime = selected if role == "parent" else trial
            call=[sys.executable,"-B",__file__,"worker",role,str(runtime),str(official),str(catalog)]
            pair[role]=json.loads(subprocess.check_output(call))
        pairs.append(pair)
    doc=dict(host=host, pairs=pairs)
    output.write_bytes(gzip.compress(json.dumps(doc,separators=(",",":")).encode(),mtime=0))


if __name__=="__main__":
    if sys.argv[1]=="worker":
        print(json.dumps(worker(sys.argv[2],*map(Path,sys.argv[3:]))))
    else:
        compare(sys.argv[1],*map(Path,sys.argv[2:]))
