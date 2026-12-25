"""Verify both original ten-minute cameras and the visible headings from their recorded frames."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
from fresh_trial import labels, read, registered_case, MEMORY
sys.path.insert(0,str(MEMORY))
from audit_camera import heading


def known():
    result = labels() | read(HERE.parents[1] / "headings.json") | read(HERE.parents[2] / "four-sampled-colors/headings.json")
    extra = HERE / "full-headings.json"
    if extra.is_file():
        result.update(read(extra))
    return result


def inspect(games, scratch):
    titles = known()
    unknown = {}
    inventory = {}
    for role in ("before","after"):
        folder = games / role
        rows = read(folder / "pictures.json")
        seen = {}
        for row in rows:
            for stamp,key in row["recent"]:
                tick = round(stamp * 20)
                if key not in seen:
                    path = folder / "pictures" / (key + ".jpg")
                    assert sha256(path.read_bytes()).hexdigest() == key
                    with Image.open(path) as picture:
                        caption, crop = heading(picture)
                    seen[key] = caption
                    if caption not in titles:
                        unknown.setdefault(caption,crop)
                inventory.setdefault(role,{}).setdefault(seen[key],tick)
    if unknown:
        keys = sorted(unknown)
        scratch.mkdir(parents=True,exist_ok=True)
        columns=4
        sheet=Image.new("RGB",(280*columns,70*((len(keys)+columns-1)//columns)),"#f6f3ed")
        d=ImageDraw.Draw(sheet)
        for i,key in enumerate(keys):
            im=unknown[key];im.thumbnail((260,42))
            x,y=i%columns*280,i//columns*70
            sheet.paste(im,(x,y))
            d.text((x,y+44),str(i)+"   "+key[:10],fill="#12251d")
        sheet.save(scratch/"headings.png")
        (scratch/"heading-keys.json").write_text(json.dumps(keys,indent=2)+"\n")
        raise ValueError(f"{len(keys)} visible headings need transcription; see {scratch}")
    return {name:{str(titles[key]):frame for key,frame in rows.items()} for name,rows in inventory.items()}


def audit(games, scratch, output):
    inventory = inspect(games,scratch)
    pins = {"before":read(HERE.parent / "release.json"),"after":read(HERE / "candidate.json")}
    report = {"players": {}, "visible_headings":inventory}
    for role in ("before","after"):
        folder=games/role
        practice=read(folder/"practice.json")
        game=read(folder/"gga_run_details.json")["per_game_results"][0]
        turns=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
        scored=registered_case(folder,"hard",role,known(),pins,seconds=600)
        output.parent.mkdir(exist_ok=True,parents=True)
        (output.parent/("full-"+role+"-rounds.json")).write_text(json.dumps(scored,indent=2)+"\n")
        report["players"][role]={"notebook":practice["notebook_sha256"],"seed":scored["seed"],"opening":scored["opening"],
                                 "game_seconds":game["elapsed_s"],"drawn":game["picture_stats"]["drawn"],"decisions":scored["decisions"],
                                 "recent_frames":scored["frames"],"requested_clicks":dict(Counter(r["tool"] for r in turns)).get("click",0),
                                 "confirmed_rounds":scored["completed"],"highest_visible_level":max(map(int,inventory[role])),
                                 "missed_decisions":scored.get("missing_decisions",[]),"raw_gateway_score":practice["raw_score"],
                                 "saved_gateway_row":practice["gateway_row"]}
    a,b=report["players"].values()
    assert (a["seed"],a["opening"])==(b["seed"],b["opening"]) and a["game_seconds"]==b["game_seconds"]==600
    output.write_text(json.dumps(report,indent=2)+"\n")
    print(report["players"])


if __name__=="__main__":
    audit(*(Path(s).resolve() for s in sys.argv[1:]))
