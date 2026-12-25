"""Count completed rounds from photographed level headings, pad changes and accepted controls."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import groupby, pairwise
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat
from stage import CASES, GOAL, HERE, controls_for

sys.path.insert(0, str(HERE.parents[1] / "one-new-light"))
from score import expected_ticks, read, read_game
sys.path.insert(0,str(HERE.parents[2]/"unfamiliar-paddle"))

FRESH = ("easy","hard","wide-easy","wide-hard")
NAMES = ("red","green","yellow","blue")


def band(channel, low, high=255):
    return channel.point([255 if low<=value<=high else 0 for value in range(256)])


def heading(image):
    strip=image.crop((0,0,image.width,round(image.height*.24)))
    r,g,b=strip.split()
    # The cream letters can be isolated even when an input darkens one of the pads.
    ink=ImageChops.darker(band(r,218),ImageChops.darker(band(g,200),band(ImageChops.subtract(r,b),32)))
    bounds=ink.getbbox()
    if not bounds:
        raise ValueError("Unreadable camera heading.")
    crop=ink.crop(bounds)
    normalized=crop.resize((160,32),Image.Resampling.BOX).point([255 if n>=128 else 0 for n in range(256)])
    return sha256(normalized.tobytes()).hexdigest(), strip.crop(bounds)


def pad_boxes(image):
    r,g,b=image.split()
    def mask(a,v,w):
        return ImageChops.darker(a,ImageChops.darker(v,w)).getbbox()
    return dict(zip(NAMES,(
        mask(band(r,175),band(g,0,42),band(b,0,42)),
        mask(band(r,0,45),band(g,80),band(b,0,45)),
        mask(band(r,178),band(g,178),band(b,0,48)),
        mask(band(r,0,45),band(g,0,45),band(b,140)),
    )))


def centers(boxes):
    return {k:((a+c)//2,(b+d)//2) for k,(a,b,c,d) in boxes.items()}


def swatch(image, point):
    x,y=point
    return ImageStat.Stat(image.crop((x-4,y-4,x+5,y+5))).median


def differs(left,right):
    return max(abs(a-b) for a,b in zip(left,right)) >= 42


def menu_boxes(image, first_pad_y):
    r,g,b=image.crop((0,0,image.width,first_pad_y)).split()
    maximum=ImageChops.lighter(r,ImageChops.lighter(g,b))
    minimum=ImageChops.darker(r,ImageChops.darker(g,b))
    gray=ImageChops.darker(band(minimum,170),band(ImageChops.subtract(maximum,minimum),0,15))
    gray=gray.filter(ImageFilter.MinFilter(7))
    half=image.width//2
    boxes={}
    for label,left,right in (("Easy Mode",0,half),("Hard Mode",half,image.width)):
        a,b,c,d=gray.crop((left,0,right,first_pad_y)).getbbox()
        assert 2.1 < (c-a)/(d-b) < 7
        boxes[label]=(a+left,b,c+left,d)
    assert abs(boxes["Easy Mode"][1]-boxes["Hard Mode"][1])<=2
    return boxes


def segments(values):
    for value,items in groupby(values,key=lambda row:row[1]):
        group=list(items)
        yield group[0][0],group[-1][0],value


def inside(point,box):
    return box[0]<=point["x"]<box[2] and box[1]<=point["y"]<box[3]


def inventory(folders, target):
    found={}
    for folder in folders:
        if not (folder/"pictures.json").exists():
            continue
        packets=read(folder/"pictures.json")
        for key in dict.fromkeys(k for p in packets for _,k in p["recent"]):
            with Image.open(folder/"pictures"/(key+".jpg")) as im:
                digest,crop=heading(im)
                found.setdefault(digest,crop)
    canvas=Image.new("RGB",(840,64*((len(found)+2)//3)),"#f4f3ef")
    draw=ImageDraw.Draw(canvas)
    for i,(digest,crop) in enumerate(sorted(found.items())):
        crop.thumbnail((265,38),Image.Resampling.LANCZOS)
        x,y=280*(i%3),64*(i//3)
        canvas.paste(crop,(x,y));draw.text((x,y+40),digest[:10],fill="black")
    canvas.save(target)
    return sorted(found)


def audit(folder,case,role,labels,builds,*,seconds=30,verified_frames=None):
    frames,turns,practice=read_game(folder,GOAL,controls_for(case),seconds=seconds,verified_frames=verified_frames)
    assert practice["notebook_sha256"]==builds[role]["notebook"]
    photos=folder/"pictures"
    unique=list(dict.fromkeys(k for _,k in frames))
    title={}
    for key in unique:
        path=photos/(key+".jpg")
        assert sha256(path.read_bytes()).hexdigest()==key
        with Image.open(path) as im:
            title[key]=labels[heading(im)[0]]
    with Image.open(photos/(unique[0]+".jpg")) as im:
        initial=pad_boxes(im)
        visible=[b for b in initial.values() if b]
        menus=menu_boxes(im,min(b[1] for b in visible))
        idle={p:swatch(im,pt) for p,pt in centers({k:b for k,b in initial.items() if b}).items()}
    assert title[unique[0]]==0
    levels=[(tick,title[k]) for tick,k in frames]
    spans=list(segments(levels))
    assert all(b>a for a,b,_ in spans),spans
    numbered=[(a,b,level) for a,b,level in spans if isinstance(level,int) and level>0]
    assert [n for _,_,n in numbered]==list(range(1,len(numbered)+1))
    # When a heading changes, find all four resting swatches afresh in an original photograph.
    boxes={}
    for a,b,level in numbered:
        assert len(idle)==4
        for key in dict.fromkeys(k for _,k in frames[a-1:b]):
            with Image.open(photos/(key+".jpg")) as im:
                candidates=pad_boxes(im)
                if any(not box for box in candidates.values()):
                    continue
                positions=centers(candidates)
                if all(not differs(swatch(im,positions[p]),idle[p]) for p in NAMES):
                    boxes[level]=candidates
                    break
        assert level in boxes,level
    lights={}
    for key in unique:
        if title[key] not in boxes:
            lights[key]=()
            continue
        with Image.open(photos/(key+".jpg")) as im:
            lights[key]=tuple(p for p,pt in centers(boxes[title[key]]).items() if differs(swatch(im,pt),idle[p]))
    timeline=[(f,lights[k]) for f,k in frames]
    actions=[]
    for request,following in pairwise(turns):
        ack=following["previous"];f=request["frame"]
        assert ack["tool"]==request["tool"] and ack["ok"] is True
        assert not any(ack.get(k) for k in ("error","dropped","replaced","notice"))
        if request["tool"]=="skip":
            continue
        assert f<ack["run_frame"]<=following["frame"]
        level=levels[f-1][1]
        target=None
        if request["tool"]=="click":
            areas=menus if level==0 else boxes.get(level,{})
            hits=[name for name,box in areas.items() if inside(request["params"],box)]
            assert len(hits)<=1
            target=hits[0] if hits else "outside"
        actions.append(dict(level=level,tool=request["tool"],point=request["params"],
                            requested=f,applied=ack["run_frame"],target=target))
    label=CASES[case][0]
    menu=[q for q in actions if q["target"] in menus]
    history=[];rounds=[]
    for a,b,level in numbered:
        clicks=[q for q in actions if q["level"]==level and q["tool"]=="click"]
        stop=clicks[0]["requested"] if clicks else b
        pulses=[dict(first=f,last=l,pads=list(v)) for f,l,v in segments(timeline[a-1:stop]) if v]
        distinct=all(len(q["pads"])==1 and q["last"]>q["first"] for q in pulses)
        shown=[q["pads"][0] for q in pulses] if distinct else []
        if len(shown)==level and shown[:-1]==history:
            expected=shown
            fmt="full replay" if level>1 else "common opening"
        elif len(shown)==1 and len(history)==level-1:
            expected=history+shown
            fmt="single addition" if shown[0]!=history[0] or clicks else "undetermined"
        else:
            expected=[];fmt="unresolved"
        advanced=level<len(numbered)
        echoes=[]
        for i,q in enumerate(clicks):
            start=q["applied"]
            end=min(len(frames),start+6,clicks[i+1]["requested"] if i+1<len(clicks) else b)
            echoes.append(next((f for f,v in timeline[start-1:end] if v==(q["target"],)),None))
        if advanced:
            assert len(menu)==1 and menu[0]["target"]==label
            assert expected and expected==[q["target"] for q in clicks],(case,role,level,shown,clicks)
            assert pulses[-1]["last"]<clicks[0]["requested"] and all(echoes),(level,echoes)
            history=expected
        rounds.append(dict(level=level,first=a,last=b,cues=pulses,format=fmt,answers=clicks,
                           echo_frames=echoes,completed=advanced))
    return dict(seed=practice["seed"],opening=unique[0],frames=len(frames),decisions=len(turns),
                requested_mode=label,menu_boxes=menus,opening_pads=initial,round_pads=boxes,
                actions=actions,last_pending=turns[-1]["params"] if turns[-1]["tool"]!="skip" else None,
                completed=sum(r["completed"] for r in rounds),rounds=rounds)


def contains_history(index):
    with index.open("rb") as stream:
        return any(json.loads(line)["history"] for line in stream)


def registered_case(folder, case, role, labels, builds, *, seconds=30, serialize=None):
    packets = read(folder/"pictures.json")
    actual = [round(seconds*20) for packet in packets for seconds, _ in packet["recent"]]
    ticks = [packet["frame"] for packet in packets]
    expected_frames,expected_turns=expected_ticks(seconds)
    complete_recent = actual == expected_frames and ticks == expected_turns
    index = folder/"camera-requests.jsonl"
    if complete_recent and (not index.is_file() or serialize is None and not contains_history(index)):
        return audit(folder,case,role,labels,builds,seconds=seconds)
    practice = read(folder/"practice.json")
    assert practice["notebook_sha256"] == builds[role]["notebook"]
    opening = packets[0]["recent"][0][1]
    assert sha256((folder/"pictures"/(opening+".jpg")).read_bytes()).hexdigest() == opening
    missing_turns = sorted(set(expected_turns)-set(ticks))
    recent_missing = sorted(set(expected_frames)-set(actual))
    receipt = dict(seed=practice["seed"],opening=opening,frames=len(set(actual)),decisions=len(ticks),
                   unverified_frames=recent_missing,recent_frames=len(set(actual)),missing_decisions=missing_turns,completed=None,rounds=[],
                   reason="Incomplete recent camera; original history unavailable")
    if not index.is_file():
        return receipt
    if serialize is None:
        try:
            from kaggle_evaluation.core.relay import Client
        except ModuleNotFoundError as exc:
            if exc.name != "kaggle_evaluation":
                raise
            receipt["reason"] = "Original history present; supply the organizer kit on PYTHONPATH to verify it"
            return receipt
        serialize = Client().serialize_request
    from camera_replay import verified_pictures
    seen = verified_pictures(folder, 20, serialize)
    if not set(seen).issubset(expected_frames):
        raise ValueError("Delivered picture is outside the registered camera window")
    missing = sorted(set(expected_frames)-seen.keys())
    supplied = [dict(frame=t,received=seen[t]["received"],jpeg=seen[t]["jpeg"])
                for t in recent_missing if t in seen]
    coverage = dict(recent_frames=len(set(actual)),history_only=supplied,missing_frames=missing,
                    missing_decisions=missing_turns,verified_requests=len(ticks))
    if missing:
        receipt.pop("unverified_frames")
        return receipt | coverage | {"frames":len(seen),"reason":"Verified history and recent strips leave missing pictures"}
    if complete_recent:
        return audit(folder,case,role,labels,builds,seconds=seconds)
    scored = audit(folder,case,role,labels,builds,seconds=seconds,
                   verified_frames=[(tick,row["jpeg"]) for tick,row in seen.items()])
    return scored | coverage


def report(root, include_clipped=True):
    labels=read(HERE/"headings.json");builds=read(HERE/"builds.json")
    pairs={}
    for case in FRESH:
        pair={role:registered_case(root/(case+"-"+role),case,role,labels,builds) for role in builds}
        assert len({v["seed"] for v in pair.values()})==len({v["opening"] for v in pair.values()})==1
        pairs[case]=pair
    for easy,hard in (("easy","hard"),("wide-easy","wide-hard")):
        assert pairs[easy]["trial"]["opening"]==pairs[hard]["trial"]["opening"]
        assert pairs[easy]["trial"]["seed"]==pairs[hard]["trial"]["seed"]
    clear=all(all(record["completed"] is not None for record in p.values())
              and p["trial"]["completed"]>=3
              and p["trial"]["completed"]>max(p[r]["completed"] for r in ("previous","selected"))
              for p in pairs.values())
    complete_formats={r["format"] for p in pairs.values() for r in p["trial"]["rounds"] if r["completed"]}
    measured=dict(cases=pairs,all_four_met_round_threshold=clear,verified_both_presentations=
                  {"single addition","full replay"}<=complete_formats)
    if include_clipped:
        clipped=audit(root/"clipped-trial","clipped","trial",labels,builds)
        assert not clipped["actions"] and clipped["last_pending"] is None
        measured["clipped"]=clipped
    return measured


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("--write",action="store_true")
    cli.add_argument("--sheet",type=Path)
    cli.add_argument("--ubuntu",action="store_true",help="Audit the four registered Ubuntu comparisons.")
    args=cli.parse_args()
    if args.sheet:
        keys=inventory(sorted(args.records.glob("*")),args.sheet)
        print("\n".join(keys))
    else:
        measured=report(args.records,include_clipped=not args.ubuntu)
        target=HERE/("results-ubuntu.json" if args.ubuntu else "results.json")
        if args.write:
            target.write_text(json.dumps(measured,indent=2)+"\n")
        else:
            assert read(target)==json.loads(json.dumps(measured))
        print({c:[p[r]["completed"] for r in ("selected","previous","trial")] for c,p in measured["cases"].items()})
