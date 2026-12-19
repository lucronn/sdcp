"""Remeasure the live jump in the guest crops and in the independent spectator recording."""

from bisect import bisect_right
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure_run import analyze
from patch_motion import HEIGHT, WIDTH, grey, locate
from spectator import read

BOX = (
    390,
    188,
    638,
    428,
)  # Original guest bounds minus the spectator's 80-pixel top trim.
PATCH = (36, 184)


def measure():
    guest, images, _ = analyze(HERE / "originals.tar.gz")
    with tarfile.open(HERE / "originals.tar.gz") as tape:
        first = json.load(tape.extractfile("evidence/first.json"))
        assert len(first["rows"]) == 2 and all(
            "key" not in row for row in first["rows"]
        )
        assert first["rows"][-1]["x"] is None
    tracks = guest["matching"]
    primary = tracks["36,184"]
    assert len(tracks) >= 2
    frames, pictures = read(HERE / "spectator.tar.xz")
    ref = grey(images[17])
    crops = {}
    for digest, jpeg in pictures.items():
        with Image.open(BytesIO(jpeg)) as img:
            crops[digest] = grey(img.crop(BOX))
    # The spectator chooses its own starting picture and supplies its own template.
    costs = {k: float(np.abs(ref - img).mean()) for k, img in crops.items()}
    ref_index = min(range(len(frames)), key=lambda i: costs[frames[i]["picture"]])
    key = frames[ref_index]["picture"]
    assert costs[key] < 3
    baseline = crops[key]
    assert locate(ref, baseline, *PATCH) == [0, 0]
    positions = {k: locate(baseline, frame, *PATCH) for k, frame in crops.items()}
    offsets = [positions[r["picture"]] for r in frames]
    onset = next(
        i
        for i in range(ref_index + 1, len(frames))
        if offsets[i] is not None and offsets[i][0] <= -3 and offsets[i][1] >= 3
    )
    landed = next(
        i
        for i in range(onset + 1, len(frames) - 1)
        if offsets[i] == offsets[i + 1] == primary["final"]
    )
    peak = max(
        (i for i in range(onset, landed) if offsets[i] is not None),
        key=lambda i: offsets[i][1],
    )
    assert abs(offsets[peak][1] - primary["at_peak"][1]) <= 2
    result = dict(
        samples=guest["frames"],
        keys_ms=guest["control_ms"],
        patches_tested=guest["tested"],
        complete_tracks=guest["complete"],
        matching_tracks={
            k: {f: r[f] for f in ("idle_range", "at_peak", "final")}
            for k, r in tracks.items()
        },
        first_strafe=first["result"],
        spectator=dict(
            delivered=len(frames),
            distinct=len(pictures),
            duration_s=round((frames[-1]["ns"] - frames[0]["ns"]) / 1e9, 2),
            ref_index=ref_index,
            mean_gray_error=round(costs[key], 2),
            first_motion=onset,
            highest=peak,
            landed=landed,
            at_peak=offsets[peak],
            final=offsets[landed],
        ),
    )
    return result, frames, pictures, offsets


def render():
    result, frames, pictures, offsets = measure()
    report = result["spectator"]
    times = [frame["ns"] for frame in frames]
    start = max(times[0], times[report["first_motion"]] - 2_000_000_000)
    end = min(times[-1], times[report["landed"]] + 2_000_000_000)
    font = ImageFont.load_default(size=24)
    origin = (BOX[0] + PATCH[0], BOX[1] + PATCH[1])
    command = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x780",
        "-r",
        "20",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(HERE / "replay.mp4"),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for tick in range(start, end, 50_000_000):
            i = max(0, bisect_right(times, tick) - 1)
            canvas = Image.new("RGB", (1280, 780), "#171b21")
            with Image.open(BytesIO(pictures[frames[i]["picture"]])) as photo:
                canvas.paste(photo, (0, 0))
            draw = ImageDraw.Draw(canvas)
            x, y = origin
            draw.rectangle(
                (x - 1, y - 1, x + WIDTH, y + HEIGHT), outline="white", width=1
            )
            caption = "Magadeath   /   Starting position"
            if offsets[i] is not None:
                dx, dy = offsets[i]
                draw.rectangle(
                    (x + dx - 2, y + dy - 2, x + dx + WIDTH + 1, y + dy + HEIGHT + 1),
                    outline="#73ffc6",
                    width=2,
                )
                caption = f"Magadeath   /   Crate moved {abs(dx)} px {'left' if dx <= 0 else 'right'}, {abs(dy)} px {'down' if dy >= 0 else 'up'}"
            draw.text((20, 736), caption, fill="white", font=font)
            draw.text((995, 736), "Live VM recording", fill="#b8c4cb", font=font)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--render"]:
        render()
    else:
        print(json.dumps(measure()[0], indent=2))
