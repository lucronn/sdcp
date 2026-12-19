"""Replay the parent, trial or a trial whose provisional changes are only observed."""
import argparse
from functools import wraps
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def measure(runtime, official, archive, mode):
    ids = json.loads((HERE / "identity.json").read_bytes())
    role = "parent" if mode == "parent" else "candidate"
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == ids[role + "_agent"]
    sys.path[:0] = [str(runtime), str(official), str(archive / "maze-retry-stairs")]
    import agent
    from replay import game, replay_turns

    frame = 0
    changes = []
    stages = []
    day = None
    original_step = agent.DungeonNavigator.step

    @wraps(original_step)
    def step(self, obs, **kwargs):
        nonlocal frame
        frame = obs.frame
        return original_step(self, obs, **kwargs)
    agent.DungeonNavigator.step = step

    def watch(obj, name, label):
        original = getattr(obj, name)
        @wraps(original)
        def traced(*args, **kw):
            value = original(*args, **kw)
            if day == "july" and frame in (7072, 7336, 7344):
                stages.append(dict(frame=frame, source=label, value=value))
            return value
        setattr(obj, name, traced)

    for obj, name, label in ((agent.BloomChase, "decide", "flower chase"), (agent, "bloom_parity_move", "parity"),
                             (agent, "rescue_flower", "short intercept"), (agent, "viable_rescue_step", "protected exit"),
                             (agent.DungeonReversals, "route", "reverse"), (agent.MazeReserves, "route", "reserve")):
        watch(obj, name, label)

    if mode != "parent":
        choose = agent.equal_flower_approach
        @wraps(choose)
        def compare(*args):
            old = args[-1]
            new = choose(*args)
            if old != new:
                changes.append(dict(frame=frame, player=args[3], charge=args[5], exit_charge=args[6], old=old, new=new))
            return old if mode == "shadow" else new
        agent.equal_flower_approach = compare

    evidence = {}
    before = archive / "maze-flower-response"
    inputs = {
        "april": (archive / "maze-next-floor/april-control-repeat", [before / "april", archive / "maze-flower-reserve/april"]),
        "september": (before / "september", [before / "september"]),
    }
    for day, (source, donors) in inputs.items():
        changes.clear()
        rows = game(source)["turns"]
        result = replay_turns(agent.DungeonNavigator(), rows, donors)
        if mode != "trial":
            assert result["matched"] == len(rows)
        evidence[day] = dict(recorded=len(rows), replay=result, proposed=changes.copy())

    day = "july"
    changes.clear()
    baseline = archive / "maze-flower-rescue"
    run = game(baseline / "july")
    assert run["served"] == run["practice"]["notebook_sha256"] == ids["parent"]
    seq = run["turns"]
    donor = before / "july-control"
    old = game(donor)["turns"]
    fork = next(i for i,(a,b) in enumerate(zip(seq,old,strict=True))
                if (a["frame"],a["image_sha256"],a["tool"],a["params"]) != (b["frame"],b["image_sha256"],b["tool"],b["params"]))
    assert fork == 1767
    nav = agent.DungeonNavigator()
    prefix = replay_turns(nav, seq[:fork], [donor])
    result = dict(matched=prefix["matched"], first_changed=prefix.get("first_changed"))
    used = 0
    if prefix["matched"] == fork:
        with gzip.open(donor / "navigator.jsonl.gz") as source:
            info = {r["frame"]: (r["info"], r["require_match"]) for r in map(json.loads, source)}
        for row in seq[fork:]:
            f = row["frame"]
            if f > 7344:
                break
            digest = row["image_sha256"]
            paths = [folder/(digest+".jpg") for folder in (baseline/"july/pictures", HERE/"pictures")]
            paths.append(baseline/"floor-52/floor-50-turn.jpg")
            picture = next(path for path in paths if path.is_file())
            jpeg = picture.read_bytes()
            assert sha256(jpeg).hexdigest() == digest
            fields, require_match = info[f]
            assert not require_match and set(fields) == {"width", "height", "fps", "grid_frames", "remaining_s"}
            assert (fields["width"], fields["height"], fields["fps"], fields["grid_frames"]) == (1600,1000,row["fps"],row["grid_frames"])
            assert abs(fields["remaining_s"] - (600-row["seconds"])) < 1e-6
            obs = SimpleNamespace(image=jpeg, info=fields, frame=f, elapsed_s=row["seconds"], last_action=row["previous"] or {})
            reply = nav.step(obs, require_match=False)
            used += 1
            if (reply.tool, reply.params) != (row["tool"], row["params"]):
                result.update(first_changed=f, selected=[row["tool"],row["params"]], replayed=[reply.tool,reply.params], picture=digest)
                break
            result["matched"] += 1
    else:
        result = prefix
    if mode != "trial":
        assert result["matched"] == 1836 and used == 69
    evidence[day] = dict(recorded_through=7344, replay=result, original_pictures=used, proposed=changes.copy(), stages=stages)
    return dict(mode=mode, source=ids[role + "_agent"], days=evidence)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("runtime", "official", "benchmarks"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("mode", choices=("parent", "trial", "shadow"))
    args=parser.parse_args()
    print(json.dumps(measure(args.runtime,args.official,args.benchmarks,args.mode),indent=2))
