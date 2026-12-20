"""Play the shared maze pictures and slow down the two measured replies on frame 512."""

from hashlib import sha256
from io import BytesIO
import json
from math import ceil
from pathlib import Path
import subprocess
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont

from verify import CONTROL, HERE, packed, CLOCK

FPS = 20
SIZE = (1200, 680)
PIC = (35, 166, 640, 400)
BAR_X, BAR_W, MAX_MS = 716, 420, 180
Y = (260, 412)
INK, MUTED, TEAL, CLAY, PAPER = "#173330", "#50645e", "#267365", "#ac4e32", "#f5f3eb"
FILM = HERE / "maze-reply.mp4"
ASSET = "b1fe2ed77fcd55a896c1b52927ec9ceff0f4c0fa49386840095b6927d4c06029"


def movie_data(asset):
    import gzip

    records = []
    sources = None
    for folder, file in [
        (CONTROL / "linux-public", HERE / "linux-control-gc.jsonl.gz"),
        (HERE / "linux-public", HERE / "linux-public/decision-gc.jsonl.gz"),
    ]:
        rows = packed(folder, "circuit.json.gz")["games"]["blarglike"]["turns"]
        frame_map = {r["frame"]: r for r in rows}
        sequence = [frame_map[f]["image_sha256"] for f in range(480, 513, 4)]
        assert sources is None or sources == sequence
        sources = sequence
        row = frame_map[512]
        assert row["tool"] == "press_key" and row["params"] == {"key": "ArrowRight"}
        clock = next(
            c
            for c in packed(folder, "clocks.json.gz")["blarglike"]
            if c["frame"] == 512
        )
        events = CLOCK["indexed"](
            [json.loads(l) for l in gzip.decompress(file.read_bytes()).splitlines()]
        )
        scoped = events[CLOCK["key"](clock["agent_clock"])]
        CLOCK["interval_totals"](scoped, clock)
        start = row["gateway_clock"]["request_start_ns"]
        end = row["gateway_clock"]["reply_ns"]
        spans = [
            ((s["start_ns"] - start) / 1e6, (s["end_ns"] - start) / 1e6)
            for s in scoped["intervals"]
            if s["generation"] == 2
        ]
        milliseconds = (end - start) / 1e6
        assert (
            all(0 <= a <= b <= milliseconds for a, b in spans)
            and abs(milliseconds - clock["relay_ms"]) <= 0.00051
        )
        records.append(
            dict(
                ms=milliseconds,
                full=spans,
                next_frame=next(r["frame"] for r in rows if r["frame"] > 512),
            )
        )
    assert records[0]["next_frame"] == 520 and records[1]["next_frame"] == 516
    assert sha256(asset.read_bytes()).hexdigest() == ASSET
    images = {}
    with tarfile.open(asset, "r|xz") as tape:
        for item in tape:
            key = Path(item.name).stem
            if key in sources and item.isfile():
                raw = tape.extractfile(item).read()
                assert sha256(raw).hexdigest() == key
                images[key] = (
                    Image.open(BytesIO(raw))
                    .convert("RGB")
                    .resize(PIC[2:], Image.Resampling.LANCZOS)
                )
    assert all(k in images for k in sources)
    return records, sources, images


def timeline(frame):
    # Start with the recorded game at 20 fps. Stretch only the reply time by 40.
    pictured = min(frame // 4, 8)
    elapsed = max(0, (frame - 32) / FPS * 1000 / 40)
    return pictured, elapsed


def length(records):
    return 32 + ceil(max(r["ms"] for r in records) * 40 / 1000 * FPS) + 48


def pos(ms):
    return BAR_X + round(BAR_W * ms / MAX_MS)


def render(asset):
    records, sources, images = movie_data(asset)
    fonts = HERE.parents[2] / "site/fonts"
    font = {
        n: ImageFont.truetype(
            str(
                fonts
                / (
                    "dm-sans-bold.ttf"
                    if n == 47
                    else "barlow-semibold.ttf"
                    if n == 32
                    else "dm-sans.ttf"
                )
            ),
            n,
        )
        for n in (19, 22, 26, 32, 47)
    }
    total = length(records)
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
        "1200x680",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(FILM),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        for n in range(total):
            index, elapsed = timeline(n)
            im = Image.new("RGB", SIZE, PAPER)
            draw = ImageDraw.Draw(im)

            def label(x, y, value, size, color=INK):
                draw.text((x, y), value, font=font[size], fill=color, anchor="lt")

            label(34, 26, "One maze move, two reply times", 47)
            label(
                36,
                93,
                "Same game picture. Same right arrow. The next picture had a deadline.",
                26,
                MUTED,
            )
            im.paste(images[sources[index]], PIC[:2])
            label(36, 592, f"Linux game  ·  frame {480 + index * 4}", 22)
            if index == 8:
                label(
                    36,
                    630,
                    "Picture held while the reply clock runs at 1/40 speed.",
                    19,
                    MUTED,
                )
            else:
                label(
                    36, 630, "Original pictures, one every 0.2 game seconds.", 19, MUTED
                )
            for i, (y, name, rec) in enumerate(
                zip(Y, ("Previous run", "Cleanup before play"), records, strict=True)
            ):
                label(BAR_X, y - 60, name, 32)
                draw.rectangle((BAR_X, y, BAR_X + BAR_W, y + 23), fill="#dfe3d9")
                if elapsed > 0:
                    draw.rectangle(
                        (BAR_X, y, pos(min(elapsed, rec["ms"])), y + 23), fill=TEAL
                    )
                    for a, b in rec["full"]:
                        if elapsed > a:
                            draw.rectangle(
                                (pos(a), y, pos(min(b, elapsed)), y + 23), fill=CLAY
                            )
                draw.line((pos(150), y - 4, pos(150), y + 28), fill=INK, width=2)
                if elapsed >= rec["ms"]:
                    label(
                        BAR_X,
                        y + 42,
                        f"{rec['ms']:.1f} ms  ·  "
                        + (
                            "next picture missed" if i == 0 else "next picture received"
                        ),
                        22,
                    )
            draw.rectangle((BAR_X, 527, BAR_X + 18, 545), fill=CLAY)
            label(BAR_X + 30, 526, "Time Python spent cleaning up memory", 22)
            label(BAR_X, 577, "Line marks the 150 ms reply deadline", 19, MUTED)
            enc.stdin.write(im.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("FFmpeg failed")
    return dict(frames=total, seconds=total / FPS, reply_ms=[r["ms"] for r in records])


if __name__ == "__main__":
    print(json.dumps(render(Path(sys.argv[1])), indent=2))
