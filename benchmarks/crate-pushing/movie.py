"""Compare both contestants on the same game clock using only original gateway pictures."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def label_font(size, bold=False):
    options = (
        Path("/usr/share/fonts/truetype/dejavu")
        / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
        Path("/System/Library/Fonts/Supplemental")
        / ("Arial Bold.ttf" if bold else "Arial.ttf"),
    )
    return ImageFont.truetype(str(next(p for p in options if p.is_file())), size)


def pictures(run):
    packets = json.loads((run / "pictures.json").read_bytes())
    return {
        round(t * 20): run / "pictures" / (key + ".jpg")
        for packet in packets
        for t, key in packet["recent"]
    }


@lru_cache(maxsize=128)
def scaled(path):
    with Image.open(path) as source:
        image = source.convert("RGB")
    image.thumbnail((594, 449), Image.Resampling.LANCZOS)
    return image


def render(raw, output):
    results = json.loads((HERE / "results.json").read_bytes())["games"]
    header, sub, note = label_font(42, True), label_font(27, True), label_font(23)
    ink, muted, bg = "#193931", "#465d53", "#f5f4ec"

    def panel(paths, tick, title, subtitle):
        im = Image.new("RGB", (1280, 720), bg)
        d = ImageDraw.Draw(im)
        d.text((30, 19), title, font=header, fill=ink)
        d.text((31, 78), subtitle, font=note, fill=muted)
        for i, (frames, label) in enumerate(
            zip(paths, ("Installed player", "Crate planner"))
        ):
            x = 29 + 625 * i
            d.text((x, 135), label, font=sub, fill=ink)
            shot = scaled(frames[tick])
            im.paste(
                shot, (x + (594 - shot.width) // 2, 189 + (449 - shot.height) // 2)
            )
        d.text((30, 655), f"Game clock   {tick / 20:.2f} s", font=sub, fill=ink)
        return im

    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1280x720",
        "-framerate",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "19",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:

        def write(im, n=1):
            data = im.tobytes()
            for _ in range(n):
                proc.stdin.write(data)

        for case, left, right, title in [
            ("original", "baseline", "trial", "Seven crates on the original board"),
            (
                "transfer",
                "transfer-installed",
                "transfer-trial",
                "A different warehouse",
            ),
        ]:
            group = results[case]
            paths = pictures(raw / left), pictures(raw / right)
            subtitle = (
                "Push each yellow crate onto a red dot. A parked crate turns green."
                if case == "original"
                else "I froze the player before opening this four-crate Boxoban puzzle."
            )
            win = group["trial"]["win_s"]
            parked = group["trial"]["first_all_parked_s"]
            seconds = win if win is not None else parked
            end = round(seconds * 20) if seconds is not None else max(paths[1])
            for tick in range(1, end):
                write(panel(paths, tick, title, subtitle))
            outcome = subtitle
            if win is not None:
                outcome = f"All {group['trial']['crates']} crates parked. The game shows its win message at {win:.2f} seconds."
            elif parked is not None:
                outcome = f"All {group['trial']['crates']} crates parked at {parked:.2f} seconds."
            write(panel(paths, end, title, outcome), 42)
            if parked is not None and win is None:
                write(
                    panel(
                        paths,
                        max(paths[1]),
                        title,
                        "The win message needs six occupied rows. This board has only four crates.",
                    ),
                    55,
                )
        im = Image.new("RGB", (1280, 720), bg)
        d = ImageDraw.Draw(im)
        d.text((45, 45), "One minute per player", font=header, fill=ink)
        for x, tag in [
            (45, "Board"),
            (510, "Installed player"),
            (870, "Crate planner"),
        ]:
            d.text((x, 183), tag, font=sub, fill=muted)
        for i, case in enumerate(("original", "smaller", "transfer")):
            group = results[case]
            name = {
                "original": "Original board",
                "smaller": "Smaller window",
                "transfer": "Boxoban test board",
            }[case]
            y = 268 + i * 88
            d.text((45, y), name, font=sub, fill=ink)
            for x, role in [(510, "installed"), (870, "trial")]:
                r = group[role]
                text = (
                    f"Won in {r['win_s']:.2f} s"
                    if r["win_s"] is not None
                    else f"{r['best_parked']} of {r['crates']} goals"
                )
                d.text((x, y), text, font=sub, fill=ink)
        d.text(
            (45, 600),
            "Wins require the final pictured push, its input receipt and the game’s win message.",
            font=note,
            fill=muted,
        )
        write(im, 100)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("raw", type=Path)
    cli.add_argument("output", type=Path)
    render(**vars(cli.parse_args()))
