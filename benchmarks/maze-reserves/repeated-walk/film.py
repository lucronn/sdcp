"""Show the first changed arrow and its cost using the two original Mac game cameras."""
import argparse
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image, ImageDraw
from score import HERE, QUAL

TEN = QUAL.parents[1] / "ten-minutes"
sys.path.insert(0, str(TEN))
from audit import ledger
from camera_stream import frames

style = run_path(str(TEN / "film.py"))
scene, panel, font = (style[key] for key in ("scene", "panel", "font"))
SIDES = (("parent", "Selected notebook", "#a9c7ff"), ("trial", "One-step trial", "#84e0ae"))


def crop(jpeg, center, position, color, arrow=None):
    with Image.open(BytesIO(jpeg)) as im:
        w, h = im.size
        tile = min(h / 22, w / 30)
        ox, oy = (w - 30 * tile) / 2, (h - 20 * tile) / 2
        y, x = divmod(center, 30)
        left = max(0, min(x + 0.5 - 6, 18))
        top = max(0, min(y + 0.5 - 3.6, 12.8))
        box = (round(ox + left * tile), round(oy + top * tile),
               round(ox + (left + 12) * tile), round(oy + (top + 7.2) * tile))
        pic = im.crop(box).resize((555, 333), Image.Resampling.NEAREST)
    cy, cx = divmod(position, 30)
    sx, sy = round((cx + 0.5 - left) * 555 / 12), round((cy + 0.5 - top) * 333 / 7.2)
    draw = ImageDraw.Draw(pic)
    draw.rounded_rectangle((sx - 24, sy - 24, sx + 24, sy + 24), radius=6, outline=color, width=3)
    if arrow:
        dx, dy = {"ArrowUp": (0, -1), "ArrowDown": (0, 1),
                  "ArrowLeft": (-1, 0), "ArrowRight": (1, 0)}[arrow]
        tip = (sx + dx * 56, sy + dy * 56)
        draw.line((sx + dx * 23, sy + dy * 23, *tip), fill="#101820", width=11)
        draw.line((sx + dx * 23, sy + dy * 23, *tip), fill=color, width=7)
        draw.polygon([tip, (sx + dx * 42 + dy * 10, sy + dy * 42 - dx * 10),
                      (sx + dx * 42 - dy * 10, sy + dy * 42 + dx * 10)], fill=color)
    return pic


def scoreboard(results):
    im, draw = scene("Did the shortcut improve the score?", "Peak points. Ubuntu's 200 s row is a checkpoint in the four-minute game.")
    for x, label, color in ((50, "Board", "#b5c4cb"), (535, "Selected", SIDES[0][2]),
                            (840, "Trial", SIDES[1][2])):
        draw.text((x, 188), label, font=font(32, True), fill=color)
    rows = [("mac-diagnostic", "Mac · Nov 18 · 200 s", "peak_200"),
            ("ubuntu-diagnostic", "Ubuntu · Nov 18 · 200 s", "peak_200"),
            ("ubuntu-diagnostic", "Ubuntu · Nov 18 · 240 s", "peak_full"),
            ("ubuntu-control", "Ubuntu · Nov 13 · 240 s", "peak_full"),
            ("ubuntu-nov19", "Ubuntu · Nov 19 · 240 s", "peak_full"),
            ("ubuntu-nov20", "Ubuntu · Nov 20 · 240 s", "peak_full")]
    for i, (case, label, cutoff) in enumerate(rows):
        scores = results["boards"][case][cutoff]
        y = 242 + 58 * i
        for x, value in ((50, label), (535, f"{scores[0]:,}"), (840, f"{scores[1]:,}")):
            draw.text((x, y), value, font=font(35, x != 50), fill="#f4f6ef")
    diagnostic = json.loads((HERE / "ubuntu-diagnostic.json").read_bytes())["players"]
    previous, trial = (diagnostic[role]["pictured_peak"] for role, _, _ in SIDES)
    note = (f"Nov 18 at four minutes  ·  Selected  {previous['floor']} floors × {previous['nutrients']} nutrients"
            f"    ·    Trial  {trial['floor']} × {trial['nutrients']}")
    draw.text((50, 605), note, font=font(25), fill="#b5c4cb")
    status = "Passed the registered maze checks." if results["gameplay_passed"] else "The selected notebook stays."
    draw.text((50, 653), status, font=font(32, True), fill="#84e0ae")
    return im


def render(root, results, destination):
    report = json.loads((root / "evidence/score.json").read_bytes())
    fork = report["first_diversion"]
    if not fork or not fork["confirmed"]:
        raise ValueError("The registered common-picture fork was not observed")
    frame = fork["frame"]
    sequence = range(frame - 24, frame + 37, 4)
    shots = {}
    arrivals = {}
    for role, _, _ in SIDES:
        rows = ledger(root / "games" / role)
        exit_frame = round(fork[role]["exit_seconds"] * 20)
        peak = report["players"][role]["pictured_peak"]
        arrivals[role] = next(row for row in rows if (row.get("hud") or {}).get("floor") == peak["floor"])
        wanted = set(sequence) | {exit_frame, peak["frame"]}
        shots[role] = {row["frame"]: (row, raw) for row, raw in
                       frames(root / "games" / role / "decisions.zst", rows) if row["frame"] in wanted}
        if set(shots[role]) != wanted:
            raise ValueError(f"Missing original {role} picture")
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
               "-r", "12", "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destination)]
    def draw_pair(title, subtitle, indices, same_room, footer):
        im, draw = scene(title, subtitle)
        for i, (role, label, color) in enumerate(SIDES):
            row, raw = shots[role][indices[i]]
            pos = row["maze_tiles"].index("@")
            hud = row["hud"]
            choice = fork["proposed" if role == "parent" else "chosen"]
            image = crop(raw, fork["position"] if same_room else pos, pos, color,
                         choice if same_room and row["frame"] == frame else None)
            if same_room:
                arrow = row["params"].get("key", "").removeprefix("Arrow")
                if row["frame"] >= frame:
                    move = f"Chose {choice.removeprefix('Arrow').upper()} at {frame / 20:.1f} s"
                else:
                    move = f"Move {arrow.lower()}" if arrow else "Wait"
                line = f"{row['seconds']:.1f} s    ·    {move}"
            else:
                line = f"Reached floor {hud['floor']} at {row['seconds']:.1f} s"
            panel(im, draw, i, label, color, image, line, f"{hud['battery']} charge    ·    {hud['nutrients']} nutrients")
        draw.text((47, 673), footer, font=font(23), fill="#b5c4cb")
        return im
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        def hold(im, ticks):
            data = im.tobytes()
            for _ in range(ticks):
                enc.stdin.write(data)
        for now in sequence:
            title = "Stuck between two squares" if now < frame else "One different arrow"
            hold(draw_pair(title, "Same maze, same clock. The outlines mark the players.",
                           (now, now), True, "Original decision pictures  ·  Blarglike  ·  November 18"),
                 24 if now == frame else 4)
        a, b = (fork[role] for role, _, _ in SIDES)
        lead = a["exit_seconds"] - b["exit_seconds"]
        delta = a["exit_hud"]["nutrients"] - b["exit_hud"]["nutrients"]
        hold(draw_pair("What happened at the stairs?",
                       f"The trial arrived {lead:.1f} seconds sooner with {delta} fewer nutrients.",
                       (round(a["exit_seconds"] * 20), round(b["exit_seconds"] * 20)), False,
                       "Each camera shows its own first picture on the next floor."), 48)
        arrival = arrivals["trial"]
        gain = arrivals["parent"]["seconds"] - arrival["seconds"]
        pickups = report["players"]["trial"]["pictured_peak"]["nutrients"] - arrival["hud"]["nutrients"]
        im, draw = scene(f"{gain:g} seconds earlier on floor {arrival['hud']['floor']}",
                         f"The trial collected {pickups} more nutrients on that floor before time ran out.")
        for i, (role, label, color) in enumerate(SIDES):
            peak = report["players"][role]["pictured_peak"]
            row, raw = shots[role][peak["frame"]]
            pos = row["maze_tiles"].index("@")
            picture = crop(raw, pos, pos, color)
            with Image.open(BytesIO(raw)) as native:
                strip = native.crop((263, 1, 675, 32)).resize((533, 40), Image.Resampling.NEAREST)
                picture.paste(strip, (11, 8))
            panel(im, draw, i, label, color, picture,
                  f"{peak['seconds']:.1f} s    ·    Floor {peak['floor']}  ×  {peak['nutrients']} nutrients",
                  f"{peak['score']:,} points")
        draw.text((47, 673), "Original score displays  ·  The first picture of each player's best score", font=font(23), fill="#b5c4cb")
        hold(im, 48)
        hold(scoreboard(results), 62)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("The video encoder failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("mac_run", "results", "destination"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    render(args.mac_run, json.loads(args.results.read_bytes()), args.destination)
