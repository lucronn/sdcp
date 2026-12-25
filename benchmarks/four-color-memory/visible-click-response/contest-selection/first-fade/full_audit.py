"""Verify both original ten-minute cameras and the visible headings from their recorded frames."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
from fresh_trial import labels, read, registered_case, MEMORY
sys.path.insert(0,str(MEMORY))
from audit_camera import heading


def final_cameras(games, players, destination):
    from runpy import run_path
    style = run_path(str(HERE.parent / "film.py"))
    cameras = {}
    for role in players:
        rows = read(games / role / "pictures.json")
        cameras[role] = {round(t * 20): key for row in rows for t, key in row["recent"]}
    shared_frames = cameras["before"].keys() & cameras["after"].keys()
    tick = max(shared_frames)
    canvas = Image.new("RGB", (1120, 553), style["PAPER"])
    draw = ImageDraw.Draw(canvas)
    draw.text((16, 10), "Ten minutes on the same memory board", font=style["font"](33, True), fill=style["INK"])
    draw.text((17, 58), f"Hard mode · Last shared camera frame at {tick/20:.2f} seconds",
              font=style["font"](20), fill=style["INK"])
    sources = {}
    for i, (role, title) in enumerate((("before", "Previous release"), ("after", "Revised release"))):
        x = 16 + 552*i
        key = cameras[role][tick]
        sources[role] = key
        draw.text((x, 99), title, font=style["font"](24, True), fill=style["INK"])
        canvas.paste(style["picture"](games / role / "pictures" / (key+".jpg")), (x, 142))
        rounds = players[role]["confirmed_rounds"]
        label = f"{rounds} verified rounds" if rounds is not None else "Incomplete camera record"
        draw.text((x, 504), label, font=style["font"](25, True), fill=style["INK"])
    canvas.save(destination)
    comparison = {
        "shared_frames": len(shared_frames),
        "matching_jpegs": sum(cameras["before"][f] == cameras["after"][f] for f in shared_frames),
    }
    return {"frame": tick, "seconds": tick/20, "jpeg_sha256": sources}, comparison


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
    first_seen = {}
    for role, captions in inventory.items():
        levels = {}
        for key, frame in captions.items():
            level = str(titles[key])
            levels[level] = min(frame, levels.get(level, frame))
        first_seen[role] = levels
    return first_seen


def audit(games, scratch, output):
    inventory = inspect(games,scratch)
    pins = {"before":read(HERE.parent / "release.json"),"after":read(HERE / "candidate.json")}
    report = {"players": {}, "visible_headings":inventory}
    controls = {}
    for role in ("before","after"):
        folder=games/role
        practice=read(folder/"practice.json")
        game=read(folder/"gga_run_details.json")["per_game_results"][0]
        turns=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
        controls[role] = {turn["frame"]: (turn["tool"], turn["params"]) for turn in turns}
        scored=registered_case(folder,"hard",role,known(),pins,seconds=600)
        output.parent.mkdir(exist_ok=True,parents=True)
        (output.parent/("full-"+role+"-rounds.json")).write_text(json.dumps(scored,indent=2)+"\n")
        report["players"][role]={"notebook":practice["notebook_sha256"],"seed":scored["seed"],"opening":scored["opening"],
                                 "game_seconds":game["elapsed_s"],"drawn":game["picture_stats"]["drawn"],"decisions":scored["decisions"],
                                 "recent_frames":scored["frames"],"requested_clicks":dict(Counter(r["tool"] for r in turns)).get("click",0),
                                 "confirmed_rounds":scored["completed"],"highest_visible_level":max(map(int,inventory[role])),
                                 "missed_decisions":scored.get("missing_decisions",[]),
                                 "gateway_errors":{field: practice[field] for field in ("agent_errors","dropped","refused")},
                                 "raw_gateway_score":practice["raw_score"],
                                 "saved_gateway_row":practice["gateway_row"]}
    a,b=report["players"].values()
    assert (a["seed"],a["opening"])==(b["seed"],b["opening"]) and a["game_seconds"]==b["game_seconds"]==600
    report["last_shared_picture"], comparison = final_cameras(games, report["players"], output.with_suffix(".png"))
    shared = controls["before"].keys() & controls["after"].keys()
    comparison["shared_decisions"] = len(shared)
    comparison["matching_controls"] = sum(controls["before"][f] == controls["after"][f] for f in shared)
    report["comparison"] = comparison
    output.write_text(json.dumps(report,indent=2)+"\n")
    print(report["players"])


if __name__=="__main__":
    audit(*(Path(s).resolve() for s in sys.argv[1:]))
