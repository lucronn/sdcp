"""Read live organizer reply times from the four published fresh-board archives."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tarfile

HERE=Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_bytes())

def summarize(ms):
    return {"turns":len(ms),"median_ms":round(median(ms),3),"max_ms":max(ms)}

def report(directory):
    pins=read(HERE/"archives.json")["files"]
    result={}
    for host in ("mac","ubuntu"):
        scores=read(HERE/(host+"-games.json"))
        for case in ("tile","gap"):
            name=f"{host}-{case}.tar.gz"
            path=directory/name
            assert sha256(path.read_bytes()).hexdigest()==pins[name]["sha256"]
            roles={}
            with tarfile.open(path) as source:
                for role in ("selected","trial"):
                    member=f"{case}-{role}/game/turns.jsonl"
                    with source.extractfile(member) as stream:
                        turns=[json.loads(line) for line in stream]
                    assert [t["frame"] for t in turns]==list(range(4,1200,4))
                    solved=round(scores[case]["runs"][role]["won_s"]*20)
                    roles[role]={"through_solve":summarize([t["relay_ms"] for t in turns if t["frame"]<=solved]),
                                 "after_solve":summarize([t["relay_ms"] for t in turns if t["frame"]>solved]),
                                 "all":summarize([t["relay_ms"] for t in turns])}
            result[f"{host}-{case}"]=roles
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archives",type=Path)
    print(json.dumps(report(p.parse_args().archives),indent=2))
