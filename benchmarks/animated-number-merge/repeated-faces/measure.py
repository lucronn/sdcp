"""Replay a complete organizer camera in a fresh process, with timing or a separate pixel audit."""
from functools import partial
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns, thread_time_ns

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


class ReadAudit:
    def __init__(self, agent):
        self.frame = None
        self.boards = []
        self.open_board = None
        self.peak_bytes = 0
        self.recognitions = 0
        self.last_seen = {}
        raw = agent.slide_number
        board = agent.sliding_board
        candidate = getattr(agent.SlidingPuzzle, "read_number", None)

        def note(cell, value, hit):
            key = sha256(cell.tobytes()).hexdigest()
            identity = cell.size, key
            self.open_board["faces"].append([cell.width,cell.height,key,value,hit,self.last_seen.get(identity)])
            self.last_seen[identity] = self.frame

        def original(cell, side=0):
            self.recognitions += 1
            value = raw(cell,side)
            if candidate is None:
                note(cell, value, False)
            return value

        def with_store(player, cell):
            previous = self.recognitions
            value = candidate(player, cell)
            note(cell,value,self.recognitions == previous)
            self.peak_bytes = max(self.peak_bytes,sum(len(k[-1]) for k in player.recognized_tiles))
            return value

        def observe(image, geometry, *args):
            self.open_board = {"frame":self.frame,"geometry":geometry,"faces":[]}
            result = board(image,geometry,*args)
            self.open_board["result"] = result
            self.boards.append(self.open_board)
            self.open_board = None
            return result

        agent.slide_number = original
        agent.sliding_board = observe
        if candidate is not None:
            agent.SlidingPuzzle.read_number = with_store


def one(package, kit, camera, log=None):
    modules = package/"installed" if (package/"installed").exists() else package/"source"
    sys.path[:0] = [str(modules),str(kit),str(BENCH/"unfamiliar-paddle")]
    import agent
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    from gga.protocol import Observation
    from platform import machine, system
    from PIL import __version__ as pillow_version

    actor = agent.Agent()
    audit = ReadAudit(agent) if log else None
    turns = read(camera/"practice.json")["steps"]
    restore = partial(Client.serialize_request, None)
    responses = []
    cpu, wall = [], []
    live_matches = 0
    for turn,ctx,fields,tools,_ in camera_turns(camera,turns,restore):
        obs = Observation(**fields)
        if audit:
            audit.frame = turn["frame"]
        start = perf_counter_ns()
        on_thread = thread_time_ns()
        choice = actor.step(obs,tools)
        cpu.append(thread_time_ns()-on_thread)
        wall.append(perf_counter_ns()-start)
        emitted = [choice.tool,choice.params]
        live_matches += emitted == [turn["tool"],turn["params"]]
        responses.append([turn["frame"],ctx["wire_sha256"],emitted])
    assert len(responses) == turns
    digest = sha256(json.dumps(responses,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    result = dict(agent=sha256((modules/"agent.py").read_bytes()).hexdigest(),notebook=sha256((package/"sdcp-contest.ipynb").read_bytes()).hexdigest(),
                  host=[system(),machine()],pillow=pillow_version,turns=turns,matches_live=live_matches,
                  response_digest=digest,cpu_ms=sum(cpu)/1e6,wall_ms=sum(wall)/1e6,first_reply_ms=wall[0]/1e6)
    if audit:
        faces = [face for board in audit.boards for face in board["faces"]]
        hits = sum(row[4] for row in faces)
        assert len(faces) == audit.recognitions + hits
        assert all(row[3] is not None and row[5] is not None for row in faces if row[4])
        result["audit"] = dict(crop_requests=len(faces),recognitions=audit.recognitions, hits=hits,
                               unique_crops=len(audit.last_seen), hits_from_earlier_frames=sum(row[4] and row[5]!=b["frame"] for b in audit.boards for row in b["faces"]),
                               unknown=sum(row[3] is None for row in faces),board_reads=len(audit.boards),
                               peak_pixel_bytes=audit.peak_bytes)
        with gzip.open(log, "wt") as stream:
            json.dump(dict(boards=audit.boards,responses=responses),stream,separators=(",",":"))
    return result


def panel(previous, trial, kit, camera, out):
    out.mkdir(parents=True,exist_ok=True)
    roles = {"previous":previous,"trial":trial}
    def run(role,path=None):
        args = [sys.executable,__file__,"one",roles[role],kit,camera]
        if path:
            args.append(path)
        return json.loads(subprocess.check_output(args))
    checked = {role:run(role,out/(role+".json.gz")) for role in roles}
    def ledger(role):
        with gzip.open(out/(role+".json.gz"),"rt") as stream:
            return json.load(stream)
    before,after = (ledger(role) for role in roles)
    assert before["responses"] == after["responses"]
    for a,b in zip(before["boards"],after["boards"],strict=True):
        assert (a["frame"],a["geometry"],a["result"]) == (b["frame"],b["geometry"],b["result"])
        assert [face[:4] for face in a["faces"]] == [face[:4] for face in b["faces"]]
    del before,after
    samples = []
    for i in range(6):
        order = list(roles) if i%2 == 0 else list(reversed(roles))
        pair = {role:run(role) for role in order}
        for role,r in pair.items():
            assert (r["response_digest"],r["notebook"],r["agent"]) == tuple(checked[role][k] for k in ("response_digest","notebook","agent"))
        samples.append(pair)
    medians = {role:{key:median(pair[role][key] for pair in samples) for key in ("cpu_ms","wall_ms","first_reply_ms")} for role in roles}
    report = dict(checked=checked, timing_pairs=samples, medians=medians,
                  percent_less_cpu=round(100*(1-medians["trial"]["cpu_ms"]/medians["previous"]["cpu_ms"]),2))
    (out/"result.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report["percent_less_cpu"], checked["trial"]["audit"],flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]
    paths = [Path(arg).resolve() for arg in sys.argv[2:]]
    if mode=="one":
        print(json.dumps(one(*paths)))
    elif mode=="panel":
        panel(*paths)
    else:
        raise ValueError(mode)
