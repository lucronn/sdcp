"""Play the two original acceptance cameras on a shared organizer clock."""

from argparse import ArgumentParser
from bisect import bisect_right
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from distant_step import journal
from survey_review import photo


def camera(root, route, card):
    _, turns, _, frames = journal(root)
    assert card["verified_finish"] and len(turns) == route["matching_decisions"]
    finish = round(20 * card["first_of_three_result_frames"]["seconds"])
    assert frames[finish] == card["first_of_three_result_frames"]["jpeg"]
    positions = route["positions"]
    ticks = [round(20 * p["seconds"]) for p in positions]
    assert all(frames[t] == p["picture"] for t, p in zip(ticks, positions, strict=True))
    coords = [(0, 0)] + [tuple(p["local_position"]) for p in positions]
    xs, ys = zip(*coords)
    scale = min(22, 163 / max(1, max(xs) - min(xs)), 270 / max(1, max(ys) - min(ys)))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    points = [(round(507 + (x - cx) * scale), round(329 - (y - cy) * scale)) for x, y in coords]
    return {
        "root": root,
        "frames": frames,
        "ticks": sorted(frames),
        "walks": ticks,
        "points": points,
        "finish": finish,
        "score": ".".join(card["printed_time"].rsplit(":", 1)),
        "notebook": route["notebook"],
    }


def timeline(cameras):
    first = max(game["ticks"][0] for game in cameras)
    last = first
    frames = []
    for finish in sorted(game["finish"] for game in cameras):
        # The game supplies 20 camera frames per second. Slow down at both exits.
        slow = max(last, finish - 27)
        frames.extend((t, 12) for t in range(last, slow, 12))
        frames.extend((t, 1) for t in range(slow, finish + 22))
        last = finish + 22
    frames.extend((t, 1) for t in range(last, last + 23))
    return frames


def render(cameras, output):
    assert len({game["notebook"] for game in cameras}) == 1
    font = Path(__file__).resolve().parents[2] / "site/fonts/dm-sans.ttf"
    title, heading, label, note, score = [ImageFont.truetype(str(font), s) for s in (43, 33, 22, 18, 32)]
    ink, gray, line, marker = "#f7f2e9", "#c2d3d2", "#95e3ca", "#f6c176"
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1256x634",
        "-r",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        output,
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for target, speed in timeline(cameras):
            frame = Image.new("RGB", (1256, 634), "#132728")
            draw = ImageDraw.Draw(frame)
            draw.text((22, 13), "One notebook finds both exits", font=title, fill=ink)
            draw.text((1230, 34), f"Playback   {speed}×", font=label, fill=gray, anchor="rt")
            for game, offset, name in zip(cameras, (0, 628), ("December", "February"), strict=True):
                t = game["ticks"][bisect_right(game["ticks"], target) - 1]
                draw.text((offset + 22, 86), name, font=heading, fill=ink)
                draw.text((offset + 22, 138), "Game camera", font=label, fill=gray)
                draw.text((offset + 414, 138), "Estimated route", font=label, fill=gray)
                with photo(game["root"], game["frames"][t]) as original:
                    region = original.crop((200, 80, 800, 680)).resize(
                        (365, 365), Image.Resampling.LANCZOS
                    )
                    frame.paste(region, (offset + 22, 180))
                draw.rounded_rectangle((offset + 405, 180, offset + 606, 545), radius=10, fill="#203739")
                count = bisect_right(game["walks"], t)
                points = [(offset + x, y) for x, y in game["points"][: count + 1]]
                if len(points) > 1:
                    draw.line(points, fill=line, width=3, joint="curve")
                for x, y in set(points):
                    draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=line)
                x, y = points[-1]
                draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=marker)
                draw.text((offset + 415, 502), f"{count} walks", font=note, fill=line)
                if t >= game["finish"]:
                    draw.text((offset + 22, 565), f"Finish   {game['score']}", font=score, fill=marker)
                else:
                    draw.text(
                        (offset + 22, 571), f"Organizer clock   {t / 20:.2f} s", font=label, fill=gray
                    )
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg could not encode the two cameras")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path, nargs=2, metavar="GAME")
    cli.add_argument("--routes", type=Path, nargs=2, required=True)
    cli.add_argument("--cards", type=Path, nargs=2, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    games = [
        camera(root, json.loads(route.read_bytes()), json.loads(card.read_bytes()))
        for root, route, card in zip(args.games, args.routes, args.cards, strict=True)
    ]
    render(games, args.output)
