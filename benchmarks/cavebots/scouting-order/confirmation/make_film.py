"""Put the two serial players on the same clock and show the new baseline at the earlier gaps."""

from argparse import ArgumentParser
from bisect import bisect_right
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from scouting_video import COLORS, DIM, FPS, INK, PAPER, SIZE, Run, font, read

LABELS = ("Released player", "Scouting trial")
LEFT = (36, 660)


def card(title, subtitle):
    image = Image.new("RGB", SIZE, PAPER)
    pen = ImageDraw.Draw(image)
    pen.text((36, 21), title, font=font(43, True), fill=INK)
    pen.text((38, 88), subtitle, font=font(25), fill=DIM)
    return image, pen


def paste_frame(image, run, left, tick):
    if tick in run.frames:
        with run.picture(tick) as raw:
            image.paste(raw.resize((582, 328), Image.Resampling.LANCZOS), (left, 203))
    else:
        ImageDraw.Draw(image).text((left + 291, 360), "No camera picture delivered",
                                  anchor="mm", font=font(24), fill=DIM)


def comparison(month, runs, tick, speed, final=False):
    clock = f"{tick // 1200}:{(tick % 1200)/20:04.1f}"
    mode = "Final scheduled picture" if final else f"{speed}× game speed"
    image, pen = card("Mining the same map, one player at a time", f"{month}    /    {mode}    /    {clock}")
    for run, label, x, color in zip(runs, LABELS, LEFT, COLORS, strict=True):
        pen.text((x, 150), label, font=font(29, True), fill=color)
        paste_frame(image, run, x, tick)
        digs = bisect_right(run.result["dig_frames"], tick)
        bought = sum(p["observed_frame"] <= tick for p in run.result["purchases"])
        pen.text((x, 558), f"Blocks dug     {digs}", font=font(30, True), fill=INK)
        pen.text((x, 615), f"Buildings paid for     {bought}", font=font(25), fill=DIM)
    return image


def previous_gaps(run):
    old = read(HERE.parent / "full-results.json")["pairs"]["aug"]["released"]
    ticks = old["delivery"]["missing_turn_frames"]
    assert len(ticks) == 2
    image, pen = card("The two turns missing from the first test", "Released player    /    August map    /    New attempt")
    for tick, x in zip(ticks, LEFT, strict=True):
        pen.text((x, 151), f"Game clock   {tick / 20:.1f} s", font=font(29, True), fill=INK)
        paste_frame(image, run, x, tick)
    pen.text((38, 575), f'New attempt    {run.result["turns"]:,} of 2,999 scheduled replies',
             font=font(30, True), fill=INK)
    pen.text((38, 635), "The earlier baseline answered 2,997.", font=font(24), fill=DIM)
    return image


def final_card(scores, selection):
    image, pen = card("What each player bought", "Each column shows blocks dug and buildings paid for.")
    for x, label, color in zip((486, 858), LABELS, COLORS, strict=True):
        pen.text((x, 170), label, font=font(27, True), fill=color)
    for y, (month, label) in zip((276, 394), (("aug", "August   /   10 min"), ("july", "July   /   90 s")), strict=True):
        pen.text((42, y), label, font=font(32, True), fill=INK)
        for x, role in zip((486, 858), ("released", "trial"), strict=True):
            arm = scores["pairs"][month][role]
            pen.text((x, y), f'{arm["excavations"]} digs · {len(arm["purchases"])} buildings',
                     font=font(25), fill=INK)
    result = "The scouting trial is the released notebook." if selection["promoted"] else "The previous notebook remains selected."
    pen.text((40, 585), result, font=font(32, True), fill=INK)
    pen.text((40, 646), "The competition practice metric for this game is survival time.", font=font(23), fill=DIM)
    return image


def render(games, target):
    scores, selection = (read(HERE / filename) for filename in ("results.json", "selection.json"))
    command = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
               "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
               "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)]
    count, cues = 0, {}
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        def show(image, frames):
            nonlocal count
            data = image.tobytes()
            for _ in range(frames):
                encoder.stdin.write(data)
            count += frames

        for month, label, seconds, speed in (("aug", "August", 600, 60), ("july", "July", 90, 10)):
            runs = [Run(games / f"{month}-{role}", scores["pairs"][month][role]) for role in ("released", "trial")]
            last = seconds * 20 - 4
            cues[month] = count / FPS
            for tick in range(4, last, speed * 20 // FPS):
                show(comparison(label, runs, tick, speed), 1)
            cues[month+"_finish"] = count / FPS
            show(comparison(label, runs, last, speed, final=True), 30)
            if month == "aug":
                cues["earlier_gaps"] = count / FPS
                show(previous_gaps(runs[0]), 45)
        cues["result"] = count / FPS
        show(final_card(scores, selection), 57)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The comparison could not be encoded")
    target.with_suffix(".json").write_text(json.dumps(dict(seconds=count/FPS, cues=cues), indent=2)+"\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path)
    parser.add_argument("movie", type=Path)
    args = parser.parse_args()
    render(args.games, args.movie)
