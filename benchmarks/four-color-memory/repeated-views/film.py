"""Render the camera feed with the two readers' observed JPEG decoder counts."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2]/"site/fonts"
CANVAS = (960, 520)
INK, MUTED, PAPER = "#172730", "#465961", "#f7f6f0"
MODES = {"decoded": "Decoded this picture", "same": "Same as the last picture", "earlier": "Reused an earlier reading"}


@lru_cache(maxsize=16)
def face(size, bold=False):
    return ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


@lru_cache(maxsize=100)
def board(path):
    with Image.open(path) as image:
        return image.convert("RGB").crop((134,139,586,591)).resize((386,386), Image.Resampling.LANCZOS)


def label(draw, xy, value, size, bold=False, color=INK):
    draw.text(xy, value, font=face(size, bold), fill=color, anchor="lt")


def view(episode, old, new):
    frame, picture = old[:2]
    assert (frame, picture, old[4]) == (new[0], new[1], new[4])
    canvas = Image.new("RGB", CANVAS, PAPER)
    d = ImageDraw.Draw(canvas)
    label(d, (30, 24), "One board, two ways to read it", 34, True)
    canvas.paste(board(episode/"pictures"/(picture+".jpg")), (28, 79))
    label(d, (29, 479), f"Game clock   {frame/20:05.2f} s", 20, color=MUTED)
    label(d, (454, 83), "Pictures decoded so far", 25, True)
    for y, title, item, color in ((152, "Previous reader", old, "#495985"), (310, "Eight-picture cache", new, "#236a57")):
        label(d, (454, y), title, 21, color=MUTED)
        label(d, (452, y+33), str(item[3]), 54, True, color)
        label(d, (454, y+104), MODES[item[2]], 21, color=color)
    return canvas


def finish(times, traces):
    canvas = Image.new("RGB", CANVAS, PAPER)
    d = ImageDraw.Draw(canvas)
    label(d, (40, 42), "Same board. Same 149 moves.", 40, True)
    label(d, (40, 143), "JPEG decodes", 25, color=MUTED)
    label(d, (40, 188), f"{traces[0][-1][3]}  →  {traces[1][-1][3]}", 51, True)
    label(d, (40, 299), "CPU time inside all 149 decisions", 25, color=MUTED)
    label(d, (40, 344), f"{times['release']['median_cpu_ns']/1e6:.0f} ms  →  {times['trial']['median_cpu_ns']/1e6:.0f} ms", 51, True)
    label(d, (40, 456), "Board A. Median of nine Linux replays per reader.", 23, color=MUTED)
    return canvas


def render(episode, old_file, new_file, times, target):
    traces = [json.loads(p.read_bytes()) for p in (old_file, new_file)]
    assert len(traces[0]) == len(traces[1]) == 596
    assert [row[0] for row in traces[0]] == list(range(1,597))
    assert [rows[-1][3] for rows in traces] == [times[role]["decodes"] for role in ("release", "trial")]
    with subprocess.Popen(["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24",
                           "-s","960x520","-r","20","-i","pipe:0","-an","-c:v","libx264","-threads","1",
                           "-preset","veryfast","-crf","22","-pix_fmt","yuv420p","-movflags","+faststart",target],
                          stdin=subprocess.PIPE) as ff:
        for old,new in zip(*traces, strict=True):
            ff.stdin.write(view(episode,old,new).tobytes())
        tail = finish(times,traces).tobytes()
        for _ in range(55):
            ff.stdin.write(tail)
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("ffmpeg could not encode the comparison")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("episode","old_trace","new_trace","cpu_measurements","output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    from score_results import cpu_times
    times = cpu_times(args.cpu_measurements)["boards"]["a"]
    render(args.episode, args.old_trace, args.new_trace, times, args.output)
