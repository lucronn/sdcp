"""Locate the actual right arrow by its JPEG and control; rejoin every profiled reply."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent/"maze-intercept-exit"
sys.path.insert(0,str(HERE.parent/"flight-opening-relay"))
from measure import measure, PARTS


def inspect(host,role,path,identity_path=HERE/"identity.json"):
    ids = json.loads(identity_path.read_bytes())
    report = measure(path,"fourth",participant=(ids[role],ids[role+"_agent"]),host=host,include_opening=False)
    prior = json.loads(gzip.decompress((PRIOR/(host+"-circuit")/"circuit.json.gz").read_bytes()))
    assert prior["notebook"] == ids["parent"]
    saved = prior["games"]["blarglike"]["turns"]
    focus = next(r for r in saved if r["frame"]==512)
    assert focus["params"] == {"key":"ArrowRight"} and focus["tool"] == "press_key"
    if host == "linux":
        assert focus["image_sha256"] == sha256((PRIOR/"linux-frame-512.jpg").read_bytes()).hexdigest()
    def signature(row):
        return row["frame"],row["image_sha256"],row["tool"],row["params"]
    gaps = []
    with tarfile.open(path) as tape:
        def lines(name):
            return [json.loads(l) for l in tape.extractfile(name).read().splitlines()]
        for game in report["order"]:
            turns = lines(game+"/turns.jsonl")
            clocks = lines(game+"/decision-timings.jsonl")
            def sample(index):
                turn, clock = turns[index],clocks[index]
                following = turns[index+1] if index+1<len(turns) else None
                assert clock["frame"]==turn["frame"]
                intervals={k[:-3]:round(clock["intervals"][k]/1e6,3) for k in PARTS}
                return dict(frame=turn["frame"],picture=turn["image_sha256"],action=[turn["tool"],turn["params"]],
                            relay_ms=turn["relay_ms"],intervals_ms=intervals,
                            agent_thread_cpu_ms=round(clock["agent_thread_cpu_ns"]/1e6,3),
                            agent_other_ms=round((clock["agent_wall_ns"]-clock["agent_thread_cpu_ns"])/1e6,3),
                            next_frame=following["frame"] if following else None,
                            next_receipt=following.get("previous") if following else None)
            for i,clock in enumerate(clocks):
                if "following_gap" in clock:
                    gaps.append(dict(game=game,turn=sample(i),gap=clock["following_gap"]))
            original = prior["games"][game]["turns"]
            unchanged = next((i for i,(old,new) in enumerate(zip(original,turns))
                              if signature(old)!=signature(new)),min(len(turns),len(original)))
            report["games"][game]["identical_starting_pictures_and_controls"] = unchanged
            if game != "blarglike":
                continue
            at = next((i for i,r in enumerate(turns) if r["frame"]==512),None)
            report["original_frame_512"] = {k:focus[k] for k in ("frame","image_sha256","tool","params","relay_ms")}
            report["at_frame_512"] = sample(at) if at is not None else None
            report["same_picture_and_right_arrow"] = [sample(i) for i,r in enumerate(turns)
                if r["image_sha256"]==focus["image_sha256"] and (r["tool"],r["params"])==(focus["tool"],focus["params"])]
    report["bounded_gaps"] = gaps
    report["delivered"] = sum(r["delivered"] for r in report["games"].values())
    report["clean"] = report["delivered"]==596 and all(not any(r[key] for key in
        ("errors","drops","replaced","refused")) for r in report["games"].values())
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host",choices=("mac","linux"))
    parser.add_argument("role",choices=("parent","candidate"))
    parser.add_argument("archive",type=Path)
    parser.add_argument("--identity", type=Path, default=HERE/"identity.json")
    a=parser.parse_args()
    print(json.dumps(inspect(a.host,a.role,a.archive,a.identity),indent=2))
