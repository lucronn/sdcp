"""Grade the race from verified organizer photographs, action receipts and scorecards."""
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

from race import BASE,BENCH,CASES,DAY,HERE,SALT


def read(path):
    return json.loads(path.read_bytes())


def first_difference(left,right):
    return next((f for f in sorted(left.keys()|right.keys()) if left.get(f)!=right.get(f)),None)


def assess(folder,kit,source,*,day=DAY,salt=SALT):
    sys.path[:0]=[str(source),str(kit)]
    from agent import track_image
    from race_score import read_race_score,read_racing_line
    from kaggle_evaluation.core.relay import Client
    camera=run_path(str(BENCH/"unfamiliar-paddle/camera_replay.py"))
    practice=read(folder/"practice.json")
    game,=list(camera["episodes"](folder))
    assert game[0]=="off_line" and practice.get("practice_seed_salt")==salt and practice["practice_date"]==day
    frames=camera["verified_pictures"](folder,20,partial(Client.serialize_request,None))
    turns=[json.loads(row) for row in (folder/"turns.jsonl").read_bytes().splitlines()]
    inputs={row["frame"]:[row["tool"],row["params"]] for row in turns}
    totals=Counter()
    stripe={}
    for tick,packet in frames.items():
        jpeg=packet["jpeg"]
        image=track_image((folder/"pictures"/(jpeg+".jpg")).read_bytes())
        screen,_=read_race_score(image)
        line=read_racing_line(image) if screen=="racing" else None
        totals[line or screen or "unread"]+=1
        stripe[tick]=line
    for row in turns:
        assert frames[row["frame"]]["jpeg"]==row["image_sha256"] and stripe[row["frame"]]==row.get("race_line")
    pictured=practice["practice_score"]
    assert sha256((folder/pictured["picture"]["image"]).read_bytes()).hexdigest()==pictured["picture"]["sha256"]
    assert pictured["value"]==practice["racing"]["best_visible"]
    report={"notebook":practice["notebook_sha256"],"game_seconds":practice["game_s"],"frames":len(frames),
            "decisions":len(inputs),"missed_decisions":practice["decision_grid"]["unobserved_points"],
            "receipts":sum(r["previous"].get("ok") is True for r in turns),"dropped":practice["dropped"],
            "refused":practice["refused"],"agent_errors":practice["agent_errors"],
            "score":pictured,"crash_scores":practice["racing"]["completed_scores"],"stripe":dict(totals),
            "opening":practice["racing_opening"]["layout_sha256"],
            "course":read(folder/"layout.json") if (folder/"layout.json").is_file() else practice.get("practice_racing_layout"),
            "raw":practice["raw_score"],"organizer_output":practice["gateway_row"]}
    return report,{f:r["jpeg"] for f,r in frames.items()},inputs,stripe


def result(root,case,kit,source,selected,trial):
    reports={}
    timelines={}
    for role,book,package in (("selected",selected,BASE),("trial",trial,HERE)):
        folder=root/(case+"-"+role)
        dest=root/(case+"-"+role+"-replay")
        subprocess.run([sys.executable,"-B",BENCH/"unfamiliar-paddle/camera_replay.py",folder,book,dest,
                        "--official",kit,"--practice-source",source],check=True,stdout=sys.stderr)
        report,pictures,inputs,stripe=assess(folder,kit,source)
        replay=read(dest/"comparison.json")
        assert replay["status"]=="matched" and replay["matching_controls"]==replay["verified_requests"]==report["decisions"]
        assert report["notebook"]==replay["notebook"]==read(package/"package.json")["notebook"]
        seed,seconds,_=CASES[case]
        assert report["game_seconds"]==seconds and (report["course"]["seed"] if report["course"] else None)==seed
        reports[role]=report
        timelines[role]=(pictures,inputs,stripe)
    a,b=timelines["selected"],timelines["trial"]
    assert reports["selected"]["opening"]==reports["trial"]["opening"]
    common=sorted(a[0].keys()&b[0].keys())
    first_action=first_difference(a[1],b[1])
    change={"first_action":first_action,"first_image":first_difference(a[0],b[0]),
            "common_frames":len(common),"identical_images":sum(a[0][f]==b[0][f] for f in common)}
    if first_action is not None:
        change["first_action_evidence"]={r:{"jpeg":v[0].get(first_action),"action":v[1].get(first_action)}
                                         for r,v in timelines.items()}
    if case=="standard":
        change["refill_and_return"]={r:{"stripe_frame_356":v[2].get(356),
             "next_green_after_356":next((f for f in sorted(v[2]) if f>=356 and v[2][f]=="green"),None),
             "jpeg_at_358":v[0].get(358)} for r,v in timelines.items()}
    return {"case":case,**reports,"comparison":change}


def pack(root,case,archive):
    with tarfile.open(archive,"x:gz",compresslevel=3) as tar:
        for role in ("selected","trial"):
            name=case+"-"+role
            folder=root/name
            for member in ("practice.json","layout.json","pictures.json","pictures","turns.jsonl","camera-requests.jsonl",
                           "submission.parquet","gga_run_details.json","race-peak.jpg"):
                tar.add(folder/member,str(Path(name)/member))
            for member in ("comparison.json","comparisons.jsonl"):
                tar.add(root/(name+"-replay")/member,str(Path(name+"-replay")/member))


if __name__=="__main__":
    if sys.argv[1]=="pack":
        pack(Path(sys.argv[2]).resolve(),sys.argv[3],Path(sys.argv[4]).resolve())
    else:
        root,case,*keywords=sys.argv[1:]
        print(json.dumps(result(Path(root).resolve(),case,*(Path(x).resolve() for x in keywords)),indent=2))
