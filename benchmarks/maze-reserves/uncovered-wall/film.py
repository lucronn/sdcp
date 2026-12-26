"""Render the recovered wall, the two actual retry moves, and their complete game scores."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image

from score import SHORT, read, shared

style = run_path(str(SHORT.parent / "repeated-walk/film.py"))
crop, scene, panel, font = (style[name] for name in ("crop", "scene", "panel", "font"))
SIDES = (("parent", "Selected player", "#a9c7ff"), ("trial", "Wall memory trial", "#84e0ae"))
GOLD = "#ffd18a"


def render(root, output):
    result = read(root / "evidence/score.json")
    if not result["eligible"]:
        raise ValueError("The original cameras and input receipts must verify")
    rows = {role: shared["ledger"](root / "games" / role) for role, _, _ in SIDES}
    trace = result["players"]["trial"]["recall"]
    lesson = next(e for e in trace["taught"] if e["additional"] and e["floor"] == 4)
    repeat = next(e for e in trace["entries"] if e["frame"] > lesson["frame"]
                  and e["terrain"] == lesson["terrain"] and e["target"] == lesson["target"])
    opening = max(e["frame"] for e in trace["entries"] if e["floor"] == lesson["floor"] and e["frame"] < lesson["frame"])
    by_frame = {r["frame"]: r for r in rows["trial"]}
    original, settled = (by_frame[f]["maze_tiles"] for f in (opening, repeat["frame"]))
    wall, = [i for i, (left, right) in enumerate(zip(original, settled)) if left == "." and right == "#"]
    reveal = next(r["frame"] for r in rows["trial"] if opening < r["frame"] < lesson["frame"]
                  and r.get("maze_tiles") and r["maze_tiles"][wall] == "#")
    fork = result["first_different_action"]
    first = fork["frame"]
    if first < repeat["frame"] or not fork["same_picture"]:
        raise ValueError("The two original games must share the fork picture after the verified recall")
    early = list(range(opening, reveal+5, 4))
    moves = list(range(first-4, first+33, 4))
    shots, endings = {}, {}
    for role, _, _ in SIDES:
        player = result["players"][role]
        peak = player["pictured_peak"]["frame"]
        visit = player["floor_four"][1]
        endings[role] = max(r["frame"] for r in rows[role]
                            if visit["entry"]["frame"] <= r["frame"] < visit["depletion"]["frame"]
                            and r.get("hud") and r["hud"]["battery"] > 0 and "@" in (r.get("maze_tiles") or ""))
        needed = set(early + moves + [peak, repeat["frame"], endings[role]])
        shots[role] = {r["frame"]: (r, data) for r, data in shared["frames"](
            root / "games" / role / "decisions.zst", rows[role]) if r["frame"] in needed}
        if set(shots[role]) != needed:
            raise ValueError("A required original game picture is missing")
    output.parent.mkdir(parents=True, exist_ok=True)
    encode = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
              "-video_size", "1280x720", "-framerate", "12", "-i", "-", "-an", "-c:v", "libx264",
              "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    def hold(im, ticks):
        raw = im.tobytes()
        for _ in range(ticks):
            proc.stdin.write(raw)

    with subprocess.Popen(encode, stdin=subprocess.PIPE) as proc:
        for f in early:
            im, d = scene("One wall made the room look new", "These are two visits to the same maze. Watch the outlined square on the left.")
            for j, (frame, label) in enumerate(((f, "First visit"), (repeat["frame"], "Next visit"))):
                r, data = shots["trial"][frame]
                pic = crop(data, wall, wall, GOLD)
                state = "Wall visible" if r["maze_tiles"][wall] == "#" else "Opening effect covers the tile"
                panel(im, d, j, label, GOLD, pic, f"{r['seconds']:.1f} s   ·   Floor 4", state)
            d.text((47, 673), "The trial remembered the exposed brick after the first run ran out of charge.", font=font(23), fill="#b5c4cb")
            hold(im, 23 if f in (opening, reveal+4) else 5)
        anchor = by_frame[first]["maze_tiles"].index("@")
        for f in moves:
            im, d = scene("Same picture. Two different moves.", "On the second visit, only the trial recognized the room where it had run out of charge.")
            for j, (role, label, color) in enumerate(SIDES):
                r, data = shots[role][f]
                pos = r["maze_tiles"].index("@")
                key = fork["selected" if role == "parent" else "trial"][1]["key"]
                pic = crop(data, anchor, pos, color, key if f == first else None)
                panel(im, d, j, label, color, pic, f"{r['seconds']:.1f} s   ·   {r['hud']['battery']} charge",
                      "Chose " + key.removeprefix("Arrow").lower() if f >= first else "Before the turn")
            d.text((47, 673), "Original Ubuntu game pictures and accepted arrows   ·   November 20 practice board", font=font(23), fill="#b5c4cb")
            hold(im, 28 if f in (first, moves[-1]) else 3)
        im, d = scene("What the new turn bought", "The last charged picture of the retry, before each player ran out.")
        for j, (role, label, color) in enumerate(SIDES):
            r, data = shots[role][endings[role]]
            pos = r["maze_tiles"].index("@")
            gain = r["hud"]["nutrients"] - result["players"][role]["floor_four"][1]["entry"]["nutrients"]
            pic = crop(data, pos, pos, color)
            with Image.open(BytesIO(data)) as camera:
                pic.paste(camera.crop((78,2,402,30)).resize((486,42), Image.Resampling.NEAREST), (11,8))
            panel(im, d, j, label, color, pic, f"{r['seconds']:.1f} s   ·   {r['hud']['battery']} charge",
                  f"{gain} pickups on this floor   ·   {r['hud']['score']} points")
        hold(im, 41)
        im, d = scene("When did each player reach its best score?", "Each panel shows the first picture with that player's highest score in four minutes.")
        for j, (role, label, color) in enumerate(SIDES):
            player = result["players"][role]
            peak = player["pictured_peak"]
            r, data = shots[role][peak["frame"]]
            pos = r["maze_tiles"].index("@")
            pic = crop(data, pos, pos, color)
            with Image.open(BytesIO(data)) as camera:
                pic.paste(camera.crop((78,2,402,30)).resize((486,42), Image.Resampling.NEAREST), (11,8))
            panel(im, d, j, label, color, pic, f"{peak['score']} points   ·   {r['seconds']:.1f} s",
                  f"Highest floor reached   {player['furthest_floor']}")
        d.text((47, 673), "Full game clocks   ·   Original scores and replayed controls", font=font(23), fill="#b5c4cb")
        hold(im, 50)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.root, args.output)
