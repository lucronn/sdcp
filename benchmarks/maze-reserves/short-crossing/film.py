"""Render the first common decision, moving pickup, crossing and full-clock result."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image
from score import HERE, frames, ledger, read

style = run_path(str(HERE.parent / "repeated-walk/film.py"))
crop, scene, panel, font = (style[name] for name in ("crop", "scene", "panel", "font"))
SIDES = (("parent", "Selected notebook", "#a9c7ff"), ("trial", "Pickup trial", "#84e0ae"))
GOLD = "#ffd18a"


def render(root, results, output):
    report = read(root / "evidence/score.json")
    if not report["eligible"] or not report["confirmed"]:
        raise ValueError("The two cameras did not verify a common first decision")
    fork = report["first_different_action"]
    first = fork["frame"]
    outcomes = report["first_outcomes"]
    origin = outcomes["trial"]["start"]
    collected = outcomes["trial"]["pickup"]["frame"]
    clocks = results["boards"]
    rows = {role: ledger(root / "games" / role) for role, _, _ in SIDES}
    first_row = next(r for r in rows["trial"] if r["frame"] == first)
    arrival = next(r for r in rows["trial"] if first < r["frame"] < collected
                   and r.get("hud") and r["hud"]["floor"] == origin["hud"]["floor"]
                   and "@" in (r["maze_tiles"] or "") and first_row["maze_tiles"][r["maze_tiles"].index("@")] == "f")
    former_tile = arrival["maze_tiles"].index("@")
    before_arrival = [r["maze_tiles"].index("@") for r in rows["trial"] if first <= r["frame"] <= arrival["frame"]]
    steps = sum(a != b for a, b in zip(before_arrival, before_arrival[1:]))
    wanted = set(range(first, collected + 1, 4))
    shots = {}
    for role, _, _ in SIDES:
        needed = wanted | {outcomes[role]["next_floor"]["frame"]}
        shots[role] = {r["frame"]: (r, raw) for r,raw in frames(root / "games" / role / "decisions.zst", rows[role])
                       if r["frame"] in needed}
        if set(shots[role]) != needed:
            raise ValueError("Missing game pictures")
    def display(im, draw, slot, label, color, shot, center, mark, arrow=None, line=None, with_hud=False):
        r, raw = shot
        hud = r["hud"]
        picture = crop(raw, center, mark, color, arrow)
        if with_hud:
            with Image.open(BytesIO(raw)) as native:
                strip = native.crop((78, 2, 402, 30)).resize((486, 42), Image.Resampling.NEAREST)
                picture.paste(strip, (11, 8))
        text = line or f"{r['seconds']:.1f} s    ·    Floor {hud['floor']}"
        panel(im, draw, slot, label, color, picture, text, f"{hud['battery']} charge    ·    {hud['nutrients']} nutrients")

    def hold(image, ticks):
        raw = image.tobytes()
        for _ in range(ticks):
            encoder.stdin.write(raw)

    output.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
            "-r", "12", "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for frame in sorted(wanted):
            if frame == first:
                title = "Take the stairs or chase the flower?"
                trigger = next(event for event in report["pursuits"] if event["frame"] == first)
                subtitle = f"The player has {trigger['charge']} charge. It learned to aim for {trigger['target']} on the next floor."
            elif frame == collected:
                title = "The trial collects a nutrient"
                subtitle = "Both panels show the same instant on their own game clock."
            else:
                title = "The flower keeps moving"
                subtitle = "Each panel follows the player. The clock and counters come from the original game."
            im, draw = scene(title, subtitle)
            for slot,(role,label,color) in enumerate(SIDES):
                shot = shots[role][frame]
                pos = shot[0]["maze_tiles"].index("@")
                arrow = fork["selected" if role == "parent" else "trial"][1]["key"] if frame == first else None
                display(im, draw, slot, label, color, shot, pos, pos, arrow)
            draw.text((47, 673), "November 20 maze  ·  Original Mac game pictures and accepted arrows", font=font(23), fill="#b5c4cb")
            hold(im, 34 if frame in (first, collected) else 2)
            if frame == arrival["frame"]:
                im, draw = scene(f"{steps} steps to where the flower was", "The gold outline marks the same tile in both pictures from the trial.")
                for slot, stamp in enumerate((first, frame)):
                    shot = shots["trial"][stamp]
                    label = "Flower here" if slot == 0 else "Player here"
                    display(im,draw,slot,label,GOLD,shot,former_tile,former_tile)
                draw.text((47, 673), "The nutrient counter is unchanged. The player keeps looking.", font=font(23), fill="#b5c4cb")
                hold(im, 36)

        a,b = (outcomes[role]["next_floor"] for role,_,_ in SIDES)
        im, draw = scene(f"What reached floor {a['hud']['floor']}?", "Each camera shows its first picture after the crossing.")
        for slot,(role,label,color) in enumerate(SIDES):
            item = outcomes[role]["next_floor"]
            shot = shots[role][item["frame"]]
            display(im,draw,slot,label,color,shot,item["position"],item["position"],with_hud=True)
        draw.text((47, 673), "Original counters above each board  ·  Mac diagnostic", font=font(23), fill="#b5c4cb")
        hold(im, 45)

        im, draw = scene("Did the detour pay off?", "November 20  ·  Best score shown in each complete game")
        for x,title,color in ((50,"Game","#b5c4cb"),(611,"Selected",SIDES[0][2]),(910,"Trial",SIDES[1][2])):
            draw.text((x,200),title,font=font(34,True),fill=color)
        for i,(host,label) in enumerate((("mac","Mac"),("ubuntu","Ubuntu"))):
            board = clocks[host + "-diagnostic"]
            for x,title in ((50,f"{label}  ·  {board['seconds']} seconds"),(611,str(board["peak"][0])),(910,str(board["peak"][1]))):
                draw.text((x,284+95*i),title,font=font(46,True),fill="#f4f6ef")
        floors = clocks["ubuntu-diagnostic"]["floor"]
        draw.text((50,520), f"Highest floor in four minutes    {floors[0]} selected    /    {floors[1]} trial", font=font(32),fill="#b5c4cb")
        conclusion = "The trial advances to the other boards." if results["primary_passed"] else "The selected notebook stays."
        draw.text((50,625),conclusion,font=font(38,True),fill=SIDES[1][2])
        hold(im, 51)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("mac_run", "results", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    render(args.mac_run, read(args.results), args.output)
