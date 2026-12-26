"""Check the original camera wire records, pictured score changes and first different actions."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import sys

from counter import digit, identify, title_ink
from run_pairs import CASES

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def frames(folder):
    timeline={}
    for packet in read(folder/"pictures.json"):
        for seconds, key in packet["recent"]:
            n=round(seconds*20)
            if timeline.setdefault(n,key) != key:
                raise ValueError(f"Conflicting picture at {n}")
    return timeline


def templates(root):
    indexes=lru_cache(maxsize=4)(frames)
    masks={}
    for number,sample in read(HERE/"counter-examples.json").items():
        folder=root/sample["folder"]
        key=indexes(folder)[sample["frame"]]
        raw=(folder/"pictures"/(key+".jpg")).read_bytes()
        if key!=sample["jpeg"] or sha256(raw).hexdigest()!=key:
            raise ValueError(f"Wrong calibration picture for {number}")
        mask,=digit(raw)
        masks[int(number)]=mask
    return masks


def score(folder, refs, serialize, *, classify_tail=None):
    from camera_replay import camera_turns
    summary=read(folder/"practice.json")
    turns={turn["frame"]:turn for turn,*_ in camera_turns(folder,summary["steps"],serialize)}
    timeline=frames(folder)
    valid=(sorted(timeline)==list(range(1,597)) and sorted(turns)==list(range(4,597,4))
           and not any(summary[k] for k in ("dropped","refused","agent_errors")))
    labels={}
    numbers={}
    for tick,key in sorted(timeline.items()):
        if key not in labels:
            parts=digit((folder/"pictures"/(key+".jpg")).read_bytes())
            labels[key]=identify(parts,refs)
        numbers[tick]=labels[key]
    changes=[]
    current=None
    for tick,n in numbers.items():
        if n is None or n==current or numbers.get(tick+1)!=n:
            continue
        if n!=0 and (current is None or n!=current+1):
            raise ValueError(f"Unexplained score at {folder.name} frame {tick}: {current} to {n}")
        changes.append(dict(score=n,frame=tick,seconds=tick/20,jpeg=timeline[tick]))
        current=n
    unknown=[i for i,n in numbers.items() if n is None and changes and i>=changes[0]["frame"]]
    title_return=None
    if classify_tail is not None and changes:
        title_return=classify_tail(folder,timeline,numbers,turns)
        if title_return:
            unknown=[i for i in unknown if i<title_return["first_frame"]]
    longest=max((sum(1 for _ in group) for _,group in groupby(enumerate(unknown),lambda pair:pair[1]-pair[0])),default=0)
    if longest>=20:
        raise ValueError(f"Counter unreadable for {longest} consecutive pictures in {folder.name}")
    title_frames=0
    if not changes and all(r["tool"]=="skip" for r in turns.values()):
        first=title_ink((folder/"pictures"/(timeline[min(timeline)]+".jpg")).read_bytes())
        if first.sum()<200:
            raise ValueError(f"Opening title ink missing in {folder.name}")
        checked={}
        for key in timeline.values():
            if key not in checked:
                mask=title_ink((folder/"pictures"/(key+".jpg")).read_bytes())
                checked[key]=(mask&first).sum()/(mask|first).sum()>.95
            title_frames+=int(checked[key])
        if title_frames!=len(timeline):
            raise ValueError(f"An unscored picture lost the opening title in {folder.name}")
    peak=max((r["score"] for r in changes),default=None)
    if peak is None and not title_frames:
        raise ValueError(f"No verified title hold or pictured score in {folder.name}")
    result=dict(seed=summary["seed"], notebook=summary["notebook_sha256"], wire_decisions=len(turns),
                camera_frames=len(timeline), complete=valid, actions=dict(Counter(r["tool"] for r in turns.values())),
                failures={k:summary[k] for k in ("dropped","refused","agent_errors")},
                pictured_high=peak,title_frames_if_unstarted=title_frames,
                gates_in_one_life=0 if title_frames else peak,
                changes=changes,unreadable_after_first_counter=len(unknown),
                unreadable_frames=unknown,last_picture=timeline[max(timeline)])
    if title_return:
        result["title_after_retry"]=title_return
    return result,turns,timeline


def split(left,right):
    _,t1,f1=left
    _,t2,f2=right
    frame=next((i for i in sorted(t1.keys()&t2.keys()) if
                (t1[i]["tool"],t1[i]["params"])!=(t2[i]["tool"],t2[i]["params"])),None)
    if frame is None:
        return None
    return dict(decision=frame,same_camera=f1[frame]==f2[frame],prior_action_schedules_match=sorted(i for i in t1 if i<frame)==sorted(i for i in t2 if i<frame),
                earlier_cameras_match=all(f1.get(i)==f2.get(i) for i in range(1,frame+1)),
                first_changed_picture=next((i for i in sorted(f1.keys()&f2.keys()) if f1[i]!=f2[i]),None),
                left={k:t1[frame][k] for k in ("tool","params")},right={k:t2[frame][k] for k in ("tool","params")})


def audit(root,kit):
    sys.path[:0]=[str(kit),str(HERE.parents[1]/"unfamiliar-paddle")]
    from kaggle_evaluation.core.relay import Client
    serialize=Client("127.0.0.1").serialize_request
    refs=templates(root)
    pins=read(HERE/"players.json")
    results={}
    for name,day,salt,_,order in CASES:
        pair={}
        for role in order:
            folder=root/("start-baseline" if (name,role)==("april1","selected") else f"{name}-{role}")
            measured=score(folder,refs,serialize)
            meta=read(folder/"practice.json")
            if (meta["practice_date"],meta["practice_seed_salt"],meta["notebook_sha256"]) != (day,salt,pins[role]):
                raise ValueError(f"Wrong game in {folder}")
            pair[role]=measured
        old,new=pair["selected"],pair["candidate"]
        if old[0]["seed"]!=new[0]["seed"] or old[2][1]!=new[2][1]:
            raise ValueError(f"Unmatched opening in {name}")
        results[name]={k:v[0] for k,v in pair.items()}
        results[name]["first_different_action"]=split(old,new)
        if name=="april1":
            mid=score(root/"gravity-pilot",refs,serialize)
            if mid[0]["seed"]!=old[0]["seed"] or mid[2][1]!=old[2][1]:
                raise ValueError("Unmatched development pilot")
            results[name]["gravity_only"]=mid[0]
            results[name]["first_different_action_with_color"]=split(mid,new)
    return results


if __name__=="__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2))
