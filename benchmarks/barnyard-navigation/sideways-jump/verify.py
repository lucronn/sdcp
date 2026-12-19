"""Check two scene observations in consecutive spectator pictures and render their movement."""

from bisect import bisect_right
from io import BytesIO
import json
from math import ceil
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from measure_run import analyze
from tower_caps import corners

WIDTH, HEIGHT = 22, 12
from spectator import read

HERE = Path(__file__).resolve().parent
# The game starts at y=80 in the public 1280x800 desktop image.
LEFT, TOP = 390, 188


def verify(guest_path=HERE / "originals.tar.gz", viewer_path=HERE / "spectator.tar.xz"):
    guest, images, samples = analyze(guest_path)
    positions = [corners(im) for im in images]
    left, right = positions[0]
    assert all(p == positions[0] for p in positions[:19])
    assert all(a is not None and b is not None for a, b in positions)

    def delta(point, origin):
        return [a - b for a, b in zip(point, origin, strict=True)]

    offsets = [delta(p[1], right) for p in positions]
    peak = max(range(19, len(positions)), key=lambda i: offsets[i][1])
    assert offsets[peak][0] <= -3 and offsets[peak][1] >= 3
    assert positions[peak][0][0] > 0
    left_peak = delta(positions[peak][0], left)
    assert left_peak[0] <= -3 and abs(left_peak[1] - offsets[peak][1]) <= 2
    assert offsets[-1] == offsets[-2] and offsets[-1][1] == 0 and offsets[-1][0] <= -3
    guest["tower_caps"] = dict(
        start=positions[0],
        at_highest_sample=positions[peak],
        peak_right_offset=offsets[peak],
        peak_left_offset=left_peak,
        final_right_offset=offsets[-1],
        first_settled_file=samples[-2]["file"],
        samples=[
            dict(file=r["file"], left=a, right=b) for r, (a, b) in zip(samples, positions, strict=True)
        ],
    )
    rows, pictures = read(viewer_path)
    measured = {}
    for digest, jpeg in pictures.items():
        with Image.open(BytesIO(jpeg)) as im:
            measured[digest] = corners(im.crop((LEFT, TOP, LEFT + 248, TOP + 240)))

    def near(a, b):
        return a is not None and max(abs(x - y) for x, y in zip(a, b, strict=True)) <= 1

    initial = next(
        i
        for i, r in enumerate(rows)
        if all(near(a, b) for a, b in zip(measured[r["picture"]], positions[0], strict=True))
    )
    reference = measured[rows[initial]["picture"]][1]
    for row in rows:
        point = measured[row["picture"]][1]
        row["offset"] = delta(point, reference) if point is not None else None
    passed = next(
        i
        for i, r in enumerate(rows)
        if i > initial and r["offset"] is not None and r["offset"][0] <= -3 and r["offset"][1] >= 3
    )
    highest = max(
        (i for i in range(passed, len(rows)) if rows[i]["offset"] is not None),
        key=lambda i: rows[i]["offset"][1],
    )
    returned = next(i for i, r in enumerate(rows) if i > highest and r["offset"] == offsets[-1])
    assert abs(rows[highest]["offset"][1] - offsets[peak][1]) <= 2
    summary = dict(
        frames=len(rows),
        different_pictures=len(pictures),
        seconds=round((rows[-1]["ns"] - rows[0]["ns"]) / 1e9, 3),
        reference_xy=reference,
        indices=dict(initial=initial, joint_motion=passed, highest=highest, vertical_return=returned),
        at_peak=rows[highest]["offset"],
        landed=rows[returned]["offset"],
    )
    return {"guest": guest, "viewer": summary}, rows, pictures


def render():
    data, rows, pictures = verify()
    proof = data["viewer"]
    marks = proof.get("indices", {})
    times = [r["ns"] for r in rows]
    fps = 15
    x, y = proof.get("reference_xy", (0, 0))
    if marks and all(i is not None for i in marks.values()):
        first = max(
            marks["initial"], bisect_right(times, times[marks["joint_motion"]] - 2_000_000_000) - 1
        )
        end = min(times[-1], times[marks["vertical_return"]] + 2_000_000_000)
    else:
        first, end = 0, times[-1]
    count = ceil((end - times[first]) * fps / 1e9) + fps
    fonts = {size: ImageFont.load_default(size=size) for size in (21, 25, 31)}
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1280x800",
            "-r",
            str(fps),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(HERE / "replay.mp4"),
        ],
        stdin=subprocess.PIPE,
    )
    try:
        for i in range(count):
            at = times[first] + round(i * 1e9 / fps)
            row = rows[bisect_right(times, at) - 1]
            with Image.open(BytesIO(pictures[row["picture"]])) as im:
                frame = Image.new("RGB", (1280, 800), "#121a20")
                frame.paste(im, (0, 0))
            draw = ImageDraw.Draw(frame)
            draw.text((22, 727), "Magadeath   /   Sideways jump", font=fonts[31], fill="white")
            draw.text(
                (24, 766), "Recorded from the SDCP public VM viewer", font=fonts[21], fill="#adc3c4"
            )
            if at >= end:
                draw.text((570, 750), "Final frame", font=fonts[21], fill="#adc3c4")
            pos = row.get("offset")
            if pos is not None:
                dx, dy = pos
                ax, ay = LEFT + x, TOP + y
                draw.rectangle((ax, ay, ax + WIDTH, ay + HEIGHT), outline="white", width=1)
                draw.rectangle(
                    (ax + dx - 2, ay + dy - 2, ax + dx + WIDTH + 2, ay + dy + HEIGHT + 2),
                    outline="#69f2b3",
                    width=2,
                )
                caption = f"Scene moved {abs(dx)} px {'left' if dx <= 0 else 'right'}, {abs(dy)} px {'down' if dy >= 0 else 'up'}"
                draw.text((735, 746), caption, font=fonts[25], fill="#94edbd")
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
    if proc.wait():
        raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--render"]:
        render()
    else:
        print(json.dumps(verify()[0], indent=2))
