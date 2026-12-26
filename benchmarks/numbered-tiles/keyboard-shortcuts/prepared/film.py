"""Show the two real cameras and which decision frames their organizers delivered."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
STYLE = run_path(str(HERE.parents[1]/"rectangular-boards/film.py"))
FONT = lru_cache(maxsize=10)(STYLE["FONT"])
PAPER, INK, DIM, GREEN = (STYLE[k] for k in ("PAPER","INK","DIM","GREEN"))
W, H, FPS = 1080, 660, 20


def read(path):
    return json.loads(path.read_bytes())


def film(case, live, evidence, destination, *, report=None, labels=("Previous player","Tables ready before play"),
         opening_title="One puzzle. Two first replies."):
    if report is None:
        report = read(evidence/"comparison.json")
    players = []
    for role in ("selected", "trial"):
        game = live/f"{case}-{role}"/"game"
        pictures = read(game/"pictures.json")
        shots = {round(t*20):game/"pictures"/(k+".jpg") for p in pictures for t,k in p["recent"]}
        turns = {t["frame"]:t for t in map(json.loads, (game/"turns.jsonl").read_bytes().splitlines())}
        for packet in map(json.loads,(game/"camera-requests.jsonl").read_bytes().splitlines()):
            for t,k in packet["history"]:
                shots.setdefault(round(t*20),game/"pictures"/(k+".jpg"))
        moves = read(evidence/(role+"-swaps.json"))
        players.append((shots, turns, [r["frame"] for r in moves], report["runs"][role]))
    assert players[0][0][4].stem == players[1][0][4].stem
    section = [
        (opening_title, "Both players read this picture and choose the same arrow.", [4]*62),
        ("Did the next turn arrive?", "The organizer asks for a decision every four game frames.", [8]*68),
        ("Follow the actual play", "Each counter advances when the camera confirms a legal tile swap.", list(range(12, min(1796,
          max(round(row[3]["game"]["won_s"]*20) for row in players)+10), 4))),
        ("The finish", "Each board and move count comes from its original Linux recording.",
         [min(1796, max(round(row[3]["game"]["won_s"]*20) for row in players)+10)]*48)]
    cmd = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x660","-r","20",
           "-i","-","-c:v","libx264","-threads","2","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(destination)]
    destination.parent.mkdir(parents=True,exist_ok=True)
    frames = 0
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for index,(title, caption, ticks) in enumerate(section):
            for tick in ticks:
                image = Image.new("RGB", (W,H), PAPER)
                draw = ImageDraw.Draw(image)
                draw.text((44,22), title, font=FONT(44,True), fill=INK)
                draw.text((44,85), caption, font=FONT(23), fill=DIM)
                draw.line((44,132,1036,132), fill="#bac8bf", width=2)
                for x,label,(shots,turns,moves,row) in zip((274,806),labels,players):
                    draw.text((x,155), label, anchor="mt", font=FONT(29,True), fill=INK)
                    board = STYLE["board_crop"](shots[tick],4,4)
                    image.paste(board,(x-board.width//2,351-board.height//2))
                    if index == 0:
                        key = turns[4]["params"]["key"].removeprefix("Arrow")
                        line = f"{key} in {row['opening_ms']:.0f} ms"
                    elif index == 1:
                        line = "Frame 8 reached the player" if 8 in turns else "No decision on frame 8"
                    else:
                        line = f"{bisect_right(moves,tick)} verified moves"
                    draw.text((x,530),line,anchor="mt",font=FONT(26,True),fill=INK)
                    if index == 1:
                        info = ("Action: "+turns[8]["params"].get("key",turns[8]["tool"]) if 8 in turns
                                else f"Next decision: frame {row['opening_frames'][1]}")
                    elif index == 3:
                        info = f"Solved at {row['game']['won_s']:.1f} s"
                    else:
                        info = ""
                    draw.text((x,572),info,anchor="mt",font=FONT(23),fill=GREEN)
                speed = "4× playback" if index == 2 else "paused"
                draw.text((44,620),f"Ubuntu   ·   Shuffle {report['shuffle']}   ·   Game clock {tick/20:.2f} s   ·   {speed}",
                          font=FONT(20),fill=DIM)
                encoder.stdin.write(image.tobytes())
                frames += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Movie encoding failed")
    return dict(host="ubuntu",case=case,shuffle=report["shuffle"],frames=frames,seconds=frames/FPS,
                opening_photo=players[0][0][4].stem,source_opening_ms=[p[3]["opening_ms"] for p in players],
                frame_eight_reached=[8 in p[1] for p in players],sha256=sha256(destination.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case")
    for name in ("live","evidence","destination","receipt"):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    a.receipt.write_text(json.dumps(film(a.case,a.live,a.evidence,a.destination),indent=2)+"\n")
