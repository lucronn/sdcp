"""Show the original flash carried between two real decision requests."""

from pathlib import Path
from runpy import run_path
import subprocess
import sys
from PIL import Image, ImageDraw

from common import HERE, SHORT, read

base = run_path(str(SHORT / "film.py"))
text, picture = (base[k] for k in ("text", "picture"))
PAPER, INK, GREEN, GRAY = (base[k] for k in ("PAPER", "INK", "GREEN", "GRAY"))


def render(root, output):
    folder = root / "serif/trial"
    seen = base["delivered"](folder)
    r = read(HERE / "replay.json")
    scored = read(HERE / "delay-games.json")["serif"]["trial"]
    start, end = r["held_on"], r["history_carried_on"]
    assert (start, end) == (12, 20) and r["first_difference"]["frame"] == end
    assert r["matches_live"] and r["actual_rounds"] == 6
    (flash,) = r["flashes_in_history"]
    (name,) = flash["cue"]["pads"]
    frames = flash["history_frames"]
    assert frames == [13, 14, 15, 16] and all(
        seen[t]["received"] == end for t in frames
    )
    for row in r["history"]:
        assert seen[row["frame"]]["jpeg"] == row["jpeg"]
    box = scored["camera"]["round_pads"]["1"][name]
    output.parent.mkdir(parents=True, exist_ok=True)

    def path(t):
        return folder / "pictures" / (seen[t]["jpeg"] + ".jpg")

    tiles = []
    for tick in frames:
        with Image.open(path(tick)) as im:
            l, t, rr, b = box
            patch = im.convert("RGB").crop((l - 12, t - 12, rr + 12, b + 12))
            patch.thumbnail((205, 185), Image.Resampling.LANCZOS)
            tiles.append(patch)
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1120x632",
        "-r",
        "20",
        "-i",
        "pipe:",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for n in range(280):
            frame = Image.new("RGB", (1120, 632), PAPER)
            draw = ImageDraw.Draw(frame)
            if n < 85:
                text(draw, (36, 23), "The game kept running during a reply.", 41, True)
                text(
                    draw,
                    (39, 89),
                    "One reply was deliberately held for 240 ms. The organizer kept its normal clock.",
                    23,
                    color=GRAY,
                )
                for i, k in enumerate((start, end)):
                    x = 35 + 554 * i
                    text(draw, (x, 149), f"Decision on frame {k}", 26, True)
                    frame.paste(picture(path(k), (505, 328)), (x, 201))
                text(
                    draw,
                    (37, 555),
                    "The decision clock jumped from frame 12 to frame 20.",
                    26,
                    True,
                )
            elif n < 170:
                text(
                    draw,
                    (36, 25),
                    "The next request brought four older pictures.",
                    38,
                    True,
                )
                text(
                    draw,
                    (38, 91),
                    "Actual crops of the blue pad  ·  all four arrived with the frame-20 decision",
                    24,
                    color=GRAY,
                )
                for i, (tick, patch) in enumerate(zip(frames, tiles)):
                    x = 42 + i * 271
                    text(draw, (x, 189), f"Frame {tick}", 25, True)
                    frame.paste(patch, (x + 15, 247))
                text(
                    draw,
                    (39, 506),
                    "The photographed flash lasted from frame 12 through frame 16.",
                    26,
                    True,
                )
                text(
                    draw,
                    (39, 562),
                    "By frame 20, the pad was back at rest.",
                    24,
                    color=GRAY,
                )
            else:
                text(
                    draw, (36, 22), "The same player, the same recorded turn.", 39, True
                )
                text(
                    draw,
                    (38, 88),
                    "Replay at frame 20  ·  both inputs have the same current picture",
                    23,
                    color=GRAY,
                )
                frame.paste(picture(path(end), (493, 320)), (37, 177))
                text(draw, (573, 194), "With its original history", 25, color=GRAY)
                text(draw, (573, 242), "Clicked blue", 36, True, color=GREEN)
                text(
                    draw, (573, 329), "With those four pictures removed", 24, color=GRAY
                )
                text(draw, (573, 379), "Waited", 36, True)
                text(
                    draw,
                    (38, 545),
                    "All 148 original replies reproduced. The live player cleared six rounds.",
                    25,
                    True,
                )
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoding failed")


if __name__ == "__main__":
    render(*(Path(p).resolve() for p in sys.argv[1:]))
