"""Restore the original cameras and qualify the two installed notebooks through normal entry points."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from platform import machine,system,python_version
from runpy import run_path
from statistics import median
import subprocess
import sys
import tarfile

from benchmark import HERE, read, save

ROLES=("release","trial")
PREVIOUS=HERE.parent/"scroll-between-turns"
BENCH=HERE.parents[1]
ORGANIZER=run_path(str(HERE.parent/"finish-line/race.py"))


def restore(root, cache):
    store=read(PREVIOUS/"archives.json")
    require=run_path(str(BENCH/"maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    cache.mkdir(parents=True,exist_ok=True)
    for tag, fresh in (("ubuntu-stock-release.tar.gz","stock"),("ubuntu-fresh-b.tar.gz","fresh-b")):
        packed=require(cache,store["release"],tag,store["files"])
        with tarfile.open(packed) as tar:
            members=[m for m in tar.getmembers() if m.name.split("/")[0]==fresh+"-release"]
            if not members:raise ValueError("Missing original release camera in "+tag)
            tar.extractall(root/"cameras",members=members,filter="data")


def archive_runs(root):
    evidence=root/"evidence"
    games={}
    def one(case,role,name,audit=False):
        out=evidence/(name+".json")
        cmd=[sys.executable,HERE/"benchmark.py",root/"cameras"/(case+"-release"),root/role,root/"kit",out,role]
        if audit:cmd.append("--audit")
        subprocess.run(cmd,check=True)
        return read(out)
    for case in ("stock","fresh-b"):
        old,new=[one(case,role,case+"-"+role,True) for role in ROLES]
        assert all(old[k]==new[k] for k in ("turns","actions_sha256","landmarks","speeds"))
        assert new["direct"]>0 and new["direct"]+new["fallback"]==len(new["landmarks"])
        boxes=new["landmarks"];canonical=json.dumps(boxes,separators=(",",":"),sort_keys=True).encode()
        games[case]=dict(turns=new["turns"],landmark_reads=len(boxes),direct=new["direct"],fallback=new["fallback"],
                         boxes=sum(len(r[2] or []) for r in boxes),boxes_sha256=sha256(canonical).hexdigest(),
                         actions_sha256=new["actions_sha256"])
    order=["release","trial","trial","release","trial","release","release","trial"]
    rows=[]
    for i,role in enumerate(order):
        r=one("stock",role,f"timing-{i+1}-{role}")
        rows.append(dict(role=role,**r))
        print(role,round(r["cpu_ms"]),flush=True)
    costs={k:median(r["cpu_ms"] for r in rows if r["role"]==k) for k in ROLES}
    report=dict(system=system(),machine=machine(),python=python_version(),games=games,timings=rows,median_cpu_ms=costs,
                reduction_percent=100*(1-costs["trial"]/costs["release"]))
    save(evidence/"benchmark.json",report)
    print(report["games"],costs,report["reduction_percent"],flush=True)


def live(root):
    case="separate-road"
    for role in ("trial","release"):
        subprocess.run([sys.executable,__file__,root,"--play",role],check=True)
    evidence=root/"evidence"
    ORGANIZER["archive"](root,case,ROLES,evidence)
    for role in ROLES:
        subprocess.run([sys.executable,__file__,root,"--score",role],check=True)
    results={role:read(evidence/(role+".json")) for role in ROLES}
    pairs=[root/(case+"-"+role) for role in ROLES]
    records=[[json.loads(line) for line in (g/"turns.jsonl").read_bytes().splitlines()] for g in pairs]
    def commands(rows):return [(r["frame"],r["image_sha256"],r["tool"],r["params"]) for r in rows]
    matches=commands(records[0])==commands(records[1])
    same_frames=results["release"]["pictures"]==results["trial"]["pictures"]
    verified=all(r["complete"] and r["reproduced"]==r["turns"] for r in results.values())
    save(evidence/"live-comparison.json",dict(matching_turns=matches,matching_frame_count=same_frames,
         complete_and_reproduced=verified,score={k:r["best"] for k,r in results.items()}))
    assert matches and same_frames and verified and results["release"]["best"]==results["trial"]["best"]
    print({k:(r["turns"],r["pictures"],r["best"]) for k,r in results.items()},flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("root",type=lambda s:Path(s).resolve())
    p.add_argument("--cache",type=Path)
    p.add_argument("--local",type=lambda s:Path(s).resolve(),nargs=3)
    group=p.add_mutually_exclusive_group(required=True)
    for key in ("benchmark","live"):group.add_argument("--"+key,action="store_true")
    for key in ("play","score"):group.add_argument("--"+key,choices=ROLES)
    a=p.parse_args()
    if a.play:
        ORGANIZER["play"](a.root,"separate-road",a.play,study=HERE)
    elif a.score:
        r=ORGANIZER["score"](a.root,"separate-road",a.score,study=HERE)
        save(a.root/"evidence"/(a.score+".json"),r)
    else:
        ORGANIZER["stage"](a.root,a.local,study=HERE,test_pattern="test_race_history_components.py")
        (a.root/"evidence").mkdir(exist_ok=True)
        if a.benchmark:
            restore(a.root,a.cache or a.root/"archives")
            archive_runs(a.root)
        else:live(a.root)
