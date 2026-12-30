"""Show the two DIVARR game screens at the same instant as the trial reaches its confirmed best score."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image, ImageDraw, ImageFont


NAME = "divarr"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def source(benchmarks, study):
    summary = read(study / "episodes/summary.json")
    registration = study / "registration.json"
    assert summary["registration"] == digest(registration)
    case = read(registration)["games"][NAME]
    assert case["exposure"] == "familiar"
    new = study / "episodes/games" / NAME
    old = benchmarks / "round-entry/restart-phrases/transfer/games" / NAME
    row = summary["games"][NAME]
    cards = []
    for role, folder, file, pin in (("r33", old, "result.json", row["previous_source"]["result"]),
                                    ("candidate", new, "capture.json", row["capture"])):
        assert digest(folder / file) == pin
        result = read(folder / file)
        player = result["players"][role]
        assert player["seed"] == case["seed"] and player["steps"] == 299
        card = player["scores"]["60"]
        assert card["records"][-1]["points"] == card["points"]
        cards.append((role, folder, result["archive"], player, card))
    canonical = read(study / "parent-comparison.json")["games"][NAME]["alternate"]
    assert canonical["replies"]["alternate"]["matched"] == 299
    assert canonical["scores"]["60"] == cards[0][-1]["points"]
    # Use the first two-picture confirmation of the trial's minute-best score.
    shot = cards[-1][-1]["records"][-1]["frame"]
    camera_script = benchmarks / "round-entry/one-less-tap/figure.py"
    path = str(camera_script.parent)
    sys.path.insert(0, path)
    try:
        select = run_path(str(camera_script))["camera"]
    finally:
        sys.path.remove(path)
    views = []
    for role, folder, archive, player, card in cards:
        timeline, images = select(folder, role, archive, player, (shot-1, shot))
        views.append(dict(role=role, screen=images[timeline[shot-1]], image=timeline[shot-1],
                          before=timeline[shot-2], points=card["points"], records=card["records"],
                          presses=player["calls"].get("press_key", 0), archive=archive["sha256"]))
    return views, case, shot


def render(benchmarks, study, output):
    views, case, shot = source(benchmarks, study)
    canvas = Image.new("RGB", (1400, 892), "#F8F5ED")
    pen = ImageDraw.Draw(canvas)
    ink, muted, rule = "#173337", "#4C6767", "#C2CBC2"
    colors = ("#915026", "#06695F")
    faces = benchmarks.parent / "site/fonts"
    def text(x, y, words, size, bold=False, color=ink, limit=1300):
        face = ImageFont.truetype(str(faces / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)
        box = pen.textbbox((x,y), words, font=face, anchor="lt")
        assert 0 <= x and box[2] <= min(x+limit, canvas.width) and box[3] < canvas.height, words
        pen.text((x, y), words, font=face, fill=color, anchor="lt")

    text(49, 37, "Could the player start DIVARR?", 55, True)
    instruction = case["registry"]["controls"].partition(". ")[2].split("\n")[0]
    text(51, 122, "Both players received this instruction", 24, color=muted)
    text(50, 161, "“" + instruction + "”", 28, True)
    pen.line((50,216,1350,216), fill=rule, width=2)
    for i, v in enumerate(views):
        x = (53, 711)[i]
        text(x, 241, ("Previous player", "Revised player")[i], 36, True, colors[i], 620)
        text(x, 299, f"At {shot/20:.2f} seconds", 24, color=muted, limit=610)
        # Keep the game canvas and its score, removing the same outside margins from both original views.
        canvas.paste(v["screen"].crop((130,10,510,390)), (x,347))
        text(x+403, 363, str(v["points"]), 61, True, colors[i], 207)
        text(x+404, 438, "best points", 22, color=muted, limit=210)
        text(x+403, 526, str(v["presses"]), 44, True, limit=200)
        text(x+404, 584, "Space presses", 22, color=muted, limit=210)
    pen.line((50,762,1350,762), fill=rule, width=2)
    text(51, 790, "One minute per player on the same seed. Scores confirmed from two consecutive game pictures.", 25)
    text(52, 837, "The previous recording used revision 33. Revision 34 matched all 299 moves on replay.", 23, color=muted)
    canvas.save(output, format="PNG")
    return dict(game=NAME, seed=case["seed"], instruction=instruction, frame=shot,
                source_summary=digest(study/"episodes/summary.json"),
                views=[{k:v[k] for k in ("role","image","before","points","presses","archive")} for v in views])


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("benchmarks","study","output"):
        p.add_argument(name,type=lambda v:Path(v).resolve())
    args = p.parse_args()
    print(json.dumps(render(args.benchmarks,args.study,args.output), indent=2))
