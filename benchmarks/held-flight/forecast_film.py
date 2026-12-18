"""Show where each method placed the player before the next organizer picture."""

import gzip
import hashlib
import json
import subprocess
import sys
from io import BytesIO
from math import dist
from pathlib import Path

from check import estimates
from PIL import Image, ImageDraw, ImageFont


def panel_coordinates(point, off, left, top):
    return off + (point[0] + 0.5 - left) * 6, 42 + (point[1] + 0.5 - top) * 6


def font(n):
    for f in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(f).is_file():
            return ImageFont.truetype(f, n)
    return ImageFont.load_default(size=n)


def render(raw, readings, out):
    with gzip.open(readings / "readings.jsonl.gz", "rt") as f:
        rows = {r["frame"]: r for r in map(json.loads, f)}
    width, height = 480, 288
    body = font(16)
    title = font(22)
    muted = "#adbac0"
    names = ("Last visible movement", "Movement + applied key")
    colors = ("#ffd078", "#8fe3ff")
    records = []
    with subprocess.Popen(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "968x374",
            "-r",
            "5/2",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            "-movflags",
            "+faststart",
            str(out),
        ],
        stdin=subprocess.PIPE,
    ) as proc:
        for frame in range(240, 480, 4):
            p, c, n = (rows.get(frame + k) for k in (-4, 0, 4))
            pred = estimates(p, c) if p and c else None
            canvas = Image.new("RGB", (968, 374), "#172026")
            draw = ImageDraw.Draw(canvas)
            valid = (
                pred is not None
                and n is not None
                and n.get("ship") is not None
                and all(row.get("ships") is not None for row in (p, c, n))
                and p["ships"] == c["ships"] == n["ships"]
                and dist(c["ship"], n["ship"]) <= 15
            )
            for side in (0, 1):
                off = 488 * side
                draw.text((off + 10, 8), names[side], fill="white", font=title)
                if not valid:
                    draw.text(
                        (off + 45, 170),
                        "No continuous player observation",
                        fill=muted,
                        font=body,
                    )
                    continue
                oldx, oldy = c["ship"]
                left = max(0, min(120, oldx - 40))
                top = max(0, min(77, oldy - 24))
                box = (left * 8, top * 8, (left + 80) * 8, (top + 48) * 8)
                picture = (raw / f"{n['frame']}.jpg").read_bytes()
                if hashlib.sha256(picture).hexdigest() != n["sha256"]:
                    raise ValueError(
                        f"Picture at frame {n['frame']} differs from the recorded game"
                    )
                with Image.open(BytesIO(picture)) as source:
                    detail = source.crop(box).resize(
                        (width, height), Image.Resampling.LANCZOS
                    )
                canvas.paste(detail, (off, 42))

                x, y = panel_coordinates(n["ship"], off, left, top)
                color = colors[side]
                draw.ellipse(
                    (x - 16, y - 16, x + 16, y + 16), outline="#72ffab", width=2
                )
                qx, qy = panel_coordinates(pred[side], off, left, top)
                draw.line((qx - 7, qy, qx + 7, qy), fill=color, width=3)
                draw.line((qx, qy - 7, qx, qy + 7), fill=color, width=3)
            sec = (frame + 4) / 20
            draw.text(
                (10, 341),
                f"{sec:.1f} s   ·   half-speed replay",
                font=body,
                fill="white",
            )
            draw.text(
                (360, 341),
                "Ring shows the player     + marks the forecast made 200 ms earlier",
                font=body,
                fill=muted,
            )
            records.append({"frame": frame + 4, "compared": bool(valid)})
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoding failed")
    return {
        "tick_count": len(records),
        "compared_ticks": sum(r["compared"] for r in records),
        "missing_frames": [r["frame"] for r in records if not r["compared"]],
        "source": "192011/base",
        "first_observed_s": 12.2,
        "last_observed_s": 24.0,
        "duration_s": 24.0,
    }


if __name__ == "__main__":
    raw, readings, out, receipt = map(Path, sys.argv[1:])
    receipt.write_text(json.dumps(render(raw, readings, out), indent=2) + "\n")
