"""Independently score each registered game using original camera and input receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from measure_buttons import opening, registered_case, read
from audit_camera import heading

CASES=read(HERE/"cases.json")
FRESH=[name for name,settings in CASES.items() if "selected" in settings[4]]


def labels():
    result={}
    for folder in (HERE.parents[2],HERE.parents[1],HERE.parent,HERE):
        for key,value in read(folder/"headings.json").items():
            assert result.get(key,value)==value
            result[key]=value
    return result


def new_headings(roots, destination):
    known=labels()
    crops={}
    for root in roots:
        for packets in sorted(root.glob("*/pictures.json")):
            for jpeg in sorted((packets.parent/"pictures").glob("*.jpg")):
                with Image.open(jpeg) as image:
                    key,crop=heading(image)
                    if key not in known:
                        crops.setdefault(key,crop)
    if not crops:
        print("No untranscribed headings")
        return
    keys=sorted(crops)
    sheet=Image.new("RGB",(840,64*((len(keys)+2)//3)),"#f6f3ec")
    draw=ImageDraw.Draw(sheet)
    for i,key in enumerate(keys):
        crop=crops[key]
        crop.thumbnail((265,38),Image.Resampling.LANCZOS)
        x,y=i%3*280,i//3*64
        sheet.paste(crop,(x,y))
        draw.text((x,y+40),f"{i}  {key[:10]}",fill="black")
    sheet.save(destination)
    destination.with_suffix(".keys").write_text("\n".join(keys)+"\n")


def report(root):
    levels=labels()
    builds=read(HERE/"builds.json")
    games={}
    for case,(mode,viewport,_,_,roles) in CASES.items():
        pair={}
        for role in roles:
            folder=root/(case+"-"+role)
            row=registered_case(folder,mode,role,levels,builds)
            start=opening(folder,"Hard Mode" if "hard" in mode else "Easy Mode")
            assert start["opening"]==row["opening"]
            with Image.open(folder/"pictures"/(row["opening"]+".jpg")) as image:
                assert list(image.size)==viewport
            row["first_reply"]=start
            if case=="clipped":
                turns=[json.loads(s) for s in (folder/"turns.jsonl").read_bytes().splitlines()]
                repeated_times=[t["relay_ms"] for t in turns[1:]]
                row["after_opening_replies"]=len(repeated_times)
                row["after_opening_relay_median_ms"]=median(repeated_times)
            pair[role]=row
        assert len({(r["seed"],r["opening"]) for r in pair.values()})==1
        games[case]=pair
    for name in ("november","december","january"):
        easy,hard=(games[name+"-"+mode]["trial"] for mode in ("easy","hard"))
        assert (easy["seed"],easy["opening"])==(hard["seed"],hard["opening"])
    def passed(row):
        return row["first_reply"]["correct"] and row["completed"] is not None and row["completed"]>=3
    fresh_pass=[c for c in FRESH if passed(games[c]["trial"])]
    formats={r["format"] for c in FRESH for r in games[c]["trial"]["rounds"] if r["completed"]}
    repeated=games["repeat-first"]["trial"]
    first,second=(next((r for r in repeated["rounds"] if r["level"]==n),{}) for n in (1,2))
    withheld=(repeated["completed"]==1 and len(first.get("cues",[]))==len(second.get("cues",[]))==1
              and first["cues"][0]["pads"]==second["cues"][0]["pads"]
              and not second["answers"] and repeated["last_pending"] is None)
    clipped=games["clipped"]["trial"]
    still=clipped["completed"]==0 and not clipped["actions"] and clipped["last_pending"] is None
    improved=[c for c in fresh_pass if all(r["completed"] is not None and
              games[c]["trial"]["completed"]>r["completed"] for role,r in games[c].items() if role!="trial")]
    return dict(cases=games,november_repaired=all(passed(games[c]["trial"]) for c in ("november-easy","november-hard")),
                fresh_three_rounds=fresh_pass,forms=sorted(formats),
                transfer_met=len(fresh_pass)==4 and {"full replay","single addition"}<=formats,
                repeated_withheld=withheld,clipped_withheld=still,improved_over_both=improved)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("roots",nargs="+",type=Path)
    cli.add_argument("--sheet",type=Path)
    cli.add_argument("--host",choices=("mac","ubuntu"),default="mac")
    cli.add_argument("--write",action="store_true")
    a=cli.parse_args()
    if a.sheet:
        new_headings(a.roots,a.sheet)
    else:
        root,=a.roots
        data=report(root)
        target=HERE/("results-"+a.host+".json")
        if a.write:
            target.write_text(json.dumps(data,indent=2)+"\n")
        else:
            assert read(target)==json.loads(json.dumps(data))
        print({k:v for k,v in data.items() if k!="cases"})
