"""Compare process CPU for two goal-camera referees on the same immutable recording."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
from time import process_time_ns


def score_once(script, game):
    spec=spec_from_file_location("maze_referee",script)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    start=process_time_ns()
    result=module.review(game)
    return {"cpu_ms":(process_time_ns()-start)/1e6,"score":result}


def compare(earlier, current, game):
    groups={"earlier":[],"current":[]}
    reference=None
    for role in ("earlier","current","current","earlier"):
        script=earlier if role=="earlier" else current
        data=json.loads(subprocess.check_output([sys.executable,__file__,script,game,"--sample"]))
        if reference is None:
            reference=data["score"]
        assert data["score"]==reference
        groups[role].append(data["cpu_ms"])
    packets=json.loads((game/"pictures.json").read_bytes())
    frames={round(s*20):key for p in packets for s,key in p["recent"]}
    return {"frames":len(frames),"unique_jpegs":len(set(frames.values())),"samples":groups,
            "score_sha256":sha256(json.dumps(reference,sort_keys=True).encode()).hexdigest()}


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("paths",type=Path,nargs="+")
    p.add_argument("--sample",action="store_true")
    a=p.parse_args()
    print(json.dumps(score_once(*a.paths) if a.sample else compare(*a.paths),indent=2))
