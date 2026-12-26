"""Check the live control correction and resubmit every recorded candidate decision to the corrected notebook."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory
from live import CAMERA, HERE
from play import BENCH, FIELD, LAYOUTS, SEEDS, TRAIL, read, save
from measure import original_files, score_game

def replay(mac, ubuntu, package, kit, output):
    sys.path[:0]=[str(kit),str(package/"installed")]
    suite=run_path(str(BENCH/"submission-output/episode-boundaries/rehearse.py"))
    book=package/"sdcp-contest.ipynb"
    assert sha256(book.read_bytes()).hexdigest()==read(HERE/"release.json")["notebook"]
    output.mkdir(parents=True)
    results={}
    for host,folder,seeds in (("mac",mac,list(SEEDS)),("ubuntu",ubuntu,["tall","fresh-tall"])):
        with suite["server"](package/"installed",kit,book,output/(host+"-listener")) as (client,_):
            for seed in seeds:
                for layout in LAYOUTS:
                    name=f"{seed}-{layout}-candidate"
                    with TemporaryDirectory() as tmp, tarfile.open(folder/(name+".tar.gz")) as tar:
                        tar.extractall(tmp,filter="data")
                        camera=Path(tmp)
                        assert read(camera/"served.json")["notebook"]==read(HERE.parent/"release.json")["notebook"]
                        rows=[json.loads(l) for l in (camera/"turns.jsonl").read_bytes().splitlines()]
                        refs=[json.loads(l) for l in (camera/"camera-requests.jsonl").read_bytes().splitlines()]
                        expected=[(ref["wire_sha256"],[r["tool"],r["params"]]) for r,ref in zip(rows,refs,strict=True)]
                        with gzip.open(output/(host+"-"+name+".jsonl.gz"),"wt") as f:
                            _,stats=suite["play"](client,(camera,len(rows)),f,expected=expected)
                        results[host+"-"+name]=stats
    save(output/"replays.json",results)
    assert all(v["matches_fresh"]==v["matches_live"]==v["turns"]==149 for v in results.values())
    print(len(results),"games",sum(v["turns"] for v in results.values()),"matching decisions")

def live(archives, original, output):
    description=read(TRAIL/"protocol.json")["description"]
    date,size=SEEDS["fresh-tall"]
    rows={}
    for role,path in (("candidate",HERE.parent),("scoped",HERE)):
        b=original_files(archives/f"fresh-tall-arrows-{role}.tar.gz")
        pin=read(path/"release.json")["notebook"]
        sc=score_game(b,pin,FIELD,size,date,12,description,CAMERA,False)
        r=[json.loads(l) for l in b["turns.jsonl"].splitlines()]
        presses=[dict(frame=v["frame"],tool=v["tool"],params=v["params"]) for v in r if v["tool"]!="skip"]
        rows[role]=dict(seed=sc["seed"],opening=sc["opening"],physical_requests=len(presses),first_request=presses[:1],
                        pickups=sc["pickups"],turns=sc["turns"],pictures=sc["pictures"],actions=sc["actions"])
    a,b=rows["candidate"],rows["scoped"]
    assert a["seed"]==b["seed"] and a["opening"]==b["opening"]
    assert a["physical_requests"]>0 and b["physical_requests"]==0 and a["turns"]==b["turns"]==59
    ref=original_files(original/"fresh-tall-sentences-candidate.tar.gz")
    actual=original_files(archives/"fresh-tall-sentences-scoped.tar.gz")
    replays=[]
    for files,path in ((ref,HERE.parent),(actual,HERE)):
        score=score_game(files,read(path/"release.json")["notebook"],FIELD,size,date,30,description,LAYOUTS["sentences"][1],False)
        turns=[json.loads(l) for l in files["turns.jsonl"].splitlines()]
        pictures=json.loads(files["pictures.json"])
        replays.append((score,[(r["frame"],r["tool"],r["params"]) for r in turns],
                         [(p["frame"],p["image"],p["recent"]) for p in pictures]))
    (first,keys,frames),(second,newkeys,newframes)=replays
    assert keys==newkeys and frames==newframes and first["events"]==second["events"] and first["seed"]==second["seed"]
    assert second["turns"]==149 and second["pictures"]==596
    data=dict(camera_only=rows,valid_layout=dict(seed=second["seed"],matched_controls=len(keys),matched_camera_frames=second["pictures"],
                    pickups=second["pickups"],pictured_resets=second["pictured_resets"],first_confirmed_pickup=second["events"][0]))
    save(output,data)
    print(data)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for mode,names in (("live",("archives","original","output")),("replay",("mac","ubuntu","package","kit","output"))):
        cmd=sub.add_parser(mode)
        for n in names:
            cmd.add_argument(n,type=lambda s:Path(s).resolve())
    a=vars(p.parse_args())
    mode=a.pop("command")
    (live if mode=="live" else replay)(**a)
