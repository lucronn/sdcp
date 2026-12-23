"""Show the original and sideways-check game cameras on their shared organizer clock."""
from argparse import ArgumentParser
from bisect import bisect_right
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from distant_step import journal
from survey_review import command, photo


def clip_range(report):
    controls = report["clock_comparison"]["controls"]
    first = controls["first_changed_seconds"]
    if first is None:
        raise ValueError("No recorded control difference")
    probe = next((p for p in report["sideways_moves"] if p["seconds"] == first), None)
    if probe is None:
        raise ValueError("The first change was not a sideways doorway check")
    start = round((first-2)*20)
    end_seconds = max(first+4, min(first+8, probe.get("forward_seconds",probe["after_seconds"])+2))
    return start, round(end_seconds*20)


def render(earlier, revised, report, output, course="April"):
    render_comparison(earlier, revised, output, clip_range(report),
                      f"Looking past a wall in the {course} maze", ("Earlier notebook", "Sideways check"))


def render_comparison(earlier, revised, output, span, title, labels):
    start, end = span
    games = (earlier, revised)
    cameras = []
    actions = []
    for game in games:
        _, turns, _, frames = journal(game)
        cameras.append(frames)
        commands = [(t["frame"],command(t)) for t in turns if command(t)]
        actions.append(([tick for tick, _ in commands], [action for _, action in commands]))
    font = Path(__file__).resolve().parents[2] / "site/fonts/dm-sans.ttf"
    heading, label, small = [ImageFont.truetype(str(font), size) for size in (32,23,19)]
    names = {"w":"Walk forward", "ArrowLeft":"Look left", "ArrowRight":"Look right", "a":"Step left", "d":"Step right"}
    enc = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x660","-r","20",
           "-i","-","-an","-c:v","libx264","-threads","2","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(enc,stdin=subprocess.PIPE) as process:
        for tick in range(start, end+1):
            page = Image.new("RGB",(1080,660),"#13252b")
            draw = ImageDraw.Draw(page)
            draw.text((27,10),title,font=heading,fill="white")
            draw.text((837,21),f"Game feed   {tick/20:.2f} s",font=small,fill="#d2e1e4")
            for i, (x, name) in enumerate(zip((28,552), labels, strict=True)):
                draw.text((x,63),name,font=label,fill="#e4efee")
                if tick in cameras[i]:
                    with photo(games[i],cameras[i][tick]) as original:
                        page.paste(original.crop((200,80,800,680)).resize((500,500),Image.Resampling.LANCZOS),(x,99))
                else:
                    draw.text((x+25,320),"No picture delivered",font=label,fill="white")
                ticks, commands = actions[i]
                idx = bisect_right(ticks,tick)-1
                if idx >= 0:
                    key,frames = commands[idx]
                    draw.text((x,614),f"{ticks[idx]/20:.1f} s   {names.get(key,key)}   ·   {frames} frames",
                              font=label,fill="#b1ead2")
            process.stdin.write(page.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("earlier","revised","report","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--course",default="April")
    args = cli.parse_args()
    render(args.earlier,args.revised,json.loads(args.report.read_bytes()),args.output,args.course)
