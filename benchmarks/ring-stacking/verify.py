"""Score original camera frames and actual delivered keys independently of the player."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
import polars as pl
from PIL import Image

CASES = {"wide": (30, 3, "2032-12-29", "ring-wide-v1"),
         "narrow": (30, 3, "2033-01-05", "ring-narrow-v1"),
         "four": (60, 4, "2033-02-05", "ring-four-v1")}


def groups(mask):
    indices = np.flatnonzero(mask)
    return [group for group in np.split(indices, np.where(np.diff(indices)>1)[0]+1) if len(group)]


def pixels(folder, identity):
    data = (folder/"pictures"/(identity+".jpg")).read_bytes()
    assert sha256(data).hexdigest() == identity
    return np.asarray(Image.open(BytesIO(data)).convert("RGB"), dtype=np.int16)


def posts(photo):
    h,w = photo.shape[:2]
    # A horizontal scan through the middle of the opening traverses all three white posts.
    stripes = groups(photo[h//2].min(axis=1)>200)
    posts = [int(np.median(b)) for b in stripes if w*.007<len(b)<w*.075]
    assert len(posts)==3
    white = photo[:,posts,:].min(axis=2)>200
    mid = next(g for g in groups(white[:,1]) if h//2 in g)
    return posts, int(mid[0]), int(mid[-1])


def read_frame(photo, centers, top, bottom, *, max_count=5):
    h,w = photo.shape[:2]
    middle = h//2
    whites = groups(photo[middle].min(axis=1)>200)
    hits = [int(np.median(v)) for v in whites if w*.007<len(v)<w*.075]
    if len(hits)!=3 or max(abs(a-b) for a,b in zip(hits,centers))>2:
        return None
    pieces = []
    for peg,x in enumerate(centers):
        line = photo[:,x]
        is_color = (line.max(axis=1)-line.min(axis=1)>90) & (line.max(axis=1)>145)
        for band in groups(is_color):
            if len(band)<3 or band[0]<h*.04 or band[-1]>bottom+4:
                continue
            y = int(np.median(band))
            row = photo[y]
            spans = groups((row.max(axis=1)-row.min(axis=1)>90) & (row.max(axis=1)>145))
            ring = next((s for s in spans if s[0]<=x<=s[-1]),None)
            if ring is None or len(ring) < w*.018:
                continue
            pieces.append((len(ring),peg,y,y<top))
    pieces.sort()
    # A repeated setup click can leave five visible rings on the four-ring course.
    if not 3<=len(pieces)<=max_count or any(b[0]-a[0]<3 for a,b in zip(pieces,pieces[1:])):
        return None
    lifted = [i for i,(_,_,_,air) in enumerate(pieces) if air]
    if len(lifted)>1:
        return None
    # At rest, a smaller ring must appear above the larger rings on its peg.
    for peg in range(3):
        levels = [y for _,p,y,air in pieces if p==peg and not air]
        if levels != sorted(levels):
            return None
    return tuple(p for _,p,_,_ in pieces), (lifted[0] if lifted else None)


def pictured_plus(photo, x, y):
    h,w=photo.shape[:2]
    if not (10<=x<w-10 and 10<=y<h-10):
        return False
    ink=photo[y-8:y+9,x-8:x+9].mean(axis=2)>45
    # The two strokes intersect near the click. A minus and a play triangle fail this check.
    return bool(ink[6:11,3:14].sum(axis=1).max()>=9
                and ink[3:14,6:11].sum(axis=0).max()>=9
                and all(ink[a:a+3,b:b+3].sum()<=2 for a in (2,12) for b in (2,12)))


def verify(folder, case, expected, *, settings=None):
    # Preserve the queue timestamps reported by the original three- and four-ring studies.
    card, _ = inspect_game(folder, case, expected, settings=settings, delivery_clock="run_frame")
    return card


def inspect_game(folder, case, expected, *, settings=None, delivery_clock="frame"):
    seconds, count, date, salt = CASES[case] if settings is None else settings
    p = json.loads((folder/"practice.json").read_bytes())
    cams = json.loads((folder/"pictures.json").read_bytes())
    turns = [json.loads(l) for l in (folder/"turns.jsonl").read_bytes().splitlines()]
    official, = json.loads((folder/"gga_run_details.json").read_bytes())["per_game_results"]
    assert pl.read_parquet(folder/"submission.parquet").to_dicts() == [p["gateway_row"]]
    assert (p["notebook_sha256"],p["practice_date"],p["practice_seed_salt"]) == (expected,date,salt)
    assert p["seed"]==official["seed"] and not {"game_id","title","genre"}.intersection(cams[0]["info"])
    assert len(cams)==len(turns)==p["steps"]
    photos, delivered = {}, []
    receipts = {}
    for idx,(c,t) in enumerate(zip(cams,turns,strict=True)):
        frame=t["frame"]
        assert (c["frame"],c["image"])==(frame,t["image_sha256"])
        for s,key in c["recent"]:
            f=round(s*20)
            assert f not in photos or photos[f]==key
            photos[f]=key
        if idx:
            prev=turns[idx-1]
            receipt=t.get("previous") or {}
            run, received = receipt.get("run_frame"), receipt.get("received_frame")
            if (receipt.get("ok") is True and receipt.get("tool")==prev["tool"]
                    and not any(receipt.get(k) for k in ("error", "dropped", "replaced"))
                    and receipt.get("frame")==frame==prev["frame"]+4
                    and type(run) is int and type(received) is int
                    and prev["frame"]<run<=received<frame):
                receipts[prev["frame"]] = receipt
                if prev["tool"]!="skip":
                    delivered.append((receipt[delivery_clock],prev["tool"],prev["params"]))
    receipt_count=len(receipts)
    target_frames=list(range(4,seconds*20,4))
    schedule=([t["frame"] for t in turns]==target_frames and sorted(photos)==list(range(1,seconds*20-3))
              and p["game_s"]==seconds and receipt_count==len(turns)-1
              and not any(p[k] for k in ("refused","dropped","agent_errors")))
    first_id=photos[min(photos)]
    layout=posts(pixels(folder,first_id))
    states={}
    for key in dict.fromkeys(photos.values()):
        states[key]=read_frame(pixels(folder,key),*layout,max_count=6 if count>=5 else 5)
    last_rest=None
    last_key=None
    lifted=None
    lifts=[]
    returns=[]
    changes=[]
    anomalies=[]
    counts=[]
    final=[]
    spaces=[t for t,tool,args in delivered if tool=="press_key" and args["key"]=="Space"]
    next_space=0
    def match_space(f):
        nonlocal next_space
        if next_space==len(spaces) or spaces[next_space]>f:
            return None
        tick=spaces[next_space]
        next_space+=1
        return tick
    for f,key in sorted(photos.items()):
        state=states[key]
        if state is None:
            continue
        pos,air=state
        if air is None and len(pos)==count and all(p==2 for p in pos):
            final.append(f)
        if key==last_key:
            continue
        last_key=key
        if air is not None:
            if lifted is None and last_rest is not None:
                if len(pos)!=len(last_rest):
                    anomalies.append({"frame":f,"reason":"ring count changed during lift"})
                    continue
                space=match_space(f)
                lifted={"rank":air,"frame":f,"photo":key,"command":space,"from":last_rest[air]}
                lifts.append(lifted)
            continue
        if last_rest is None or len(pos)!=len(last_rest):
            counts.append({"frame":f,"count":len(pos),"photo":key})
            if last_rest is not None and (any(pos) or not any(k=="click" and 0<=f-t<=20 for t,k,_ in delivered)):
                anomalies.append({"frame":f,"reason":"uncredited ring-count change"})
        elif pos!=last_rest:
            diff=[i for i,(a,b) in enumerate(zip(last_rest,pos,strict=True)) if a!=b]
            rank=diff[0]
            src,dst=last_rest[rank],pos[rank]
            space=match_space(f)
            legal=(len(diff)==1 and not any(p in (src,dst) for p in last_rest[:rank])
                   and lifted is not None and lifted["rank"]==rank and lifted["from"]==src
                   and lifted["command"] is not None and 0<=lifted["frame"]-lifted["command"]<=20
                   and space is not None and lifted["command"]<space<=f and f-space<=32)
            changes.append({"frame":f,"seconds":f/20,"ring":rank+1,"from":src+1,"to":dst+1,
                            "drop_delivered":space,"photo":key,"lift":lifted,"legal_and_delivered":bool(legal)})
            if not legal:
                anomalies.append({"frame":f,"reason":"unverified transfer"})
            lifted=None
        else:
            if lifted is not None:
                drop=match_space(f)
                valid=(lifted["command"] is not None and drop is not None and lifted["command"]<drop<=f
                       and f-drop<=32 and 0<=lifted["frame"]-lifted["command"]<=20)
                returns.append({"frame":f,"photo":key,"ring":lifted["rank"]+1,"peg":lifted["from"]+1,
                                "lift":lifted,"drop_delivered":drop,"verified":valid})
                if not valid:
                    anomalies.append({"frame":f,"reason":"unverified same-peg drop"})
            lifted=None
        last_rest=pos
    allowed=all((t=="press_key" and params.get("key") in {"ArrowLeft","ArrowRight","Space"}) or
                (count >= 4 and t=="click") for _,t,params in delivered)
    clicks=[]
    for turn in turns:
        if turn["tool"]=="click":
            x,y=(turn["params"][k] for k in ("x","y"))
            clicks.append({"frame":turn["frame"],"photo":turn["image_sha256"],"point":[x,y],
                           "pictured_plus":pictured_plus(pixels(folder,turn["image_sha256"]),x,y)})
    if clicks:
        keys=[t["frame"] for t in turns if t["tool"]=="press_key"]
        allowed=(allowed and len(clicks)==count-3 and all(c["pictured_plus"] for c in clicks)
                 and (not keys or clicks[-1]["frame"]<min(keys)))
    if count >= 4 and any(entry["count"]==count for entry in counts):
        allowed=allowed and len(clicks)==count-3
    success=bool(schedule and allowed and len(final)>=2 and len(changes)==2**count-1 and not anomalies
                 and next_space==len(spaces) and last_rest==(2,)*count)
    drops=len(returns)+len(changes)
    card = {"case":case,"notebook":expected,"seed":p["seed"],"game_seconds":p["game_s"],
            "decisions":len(turns),"receipts":receipt_count,"camera_frames":len(photos),
            "complete_schedule":schedule,"controls":dict(Counter(t["tool"] for t in turns)),
            "delivered_controls_allowed":allowed,"orders":len(delivered),
            "setup":counts,"clicks":clicks,"transfers":changes,"unverified":anomalies,"completed":success,
            "space_presses":len(spaces),"credited_lifts_and_drops":next_space,
            "same_peg_returns":returns,"game_drops":drops,"minimum_drops":2**count-1,
            "minimum_met":success and drops==2**count-1,"first_final_s":final[0]/20 if final else None,"final_frames":len(final),
            "last_settled":last_rest,"official":p["gateway_row"],"raw":official["score"],
            "first_photo":first_id,"final_photo":photos[final[-1]] if final else None}
    return card, dict(practice=p, official=official, cameras=cams, turns=turns,
                      photos=photos, states=states, lifts=lifts, receipts=receipts)


if __name__=="__main__":
    print(json.dumps(verify(Path(sys.argv[1]),sys.argv[2],sys.argv[3]),indent=2))
