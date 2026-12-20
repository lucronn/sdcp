"""Render the actual Linux pictures and the exact cells first consulted in each layout."""

import argparse
import gzip
import json
import subprocess
import sys
import tarfile
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[3] / "site/fonts"
ASSET = "b1fe2ed77fcd55a896c1b52927ec9ceff0f4c0fa49386840095b6927d4c06029"


def read_tape(path):
    assert sha256(path.read_bytes()).hexdigest() == ASSET
    images = {}
    with tarfile.open(path, "r|xz") as tape:
        for item in tape:
            if item.isfile() and item.name.startswith("pictures/"):
                jpeg = tape.extractfile(item).read()
                assert item.name == "pictures/" + sha256(jpeg).hexdigest() + ".jpg"
                images[Path(item.name).stem] = jpeg
    return images


def cell_history(directory):
    queries = json.loads((HERE / "queries.json").read_bytes())
    notebook = (HERE / "candidate.ipynb").read_bytes()
    assert (
        sha256(notebook).hexdigest()
        == json.loads((HERE / "identity.json").read_bytes())["candidate"]
    )
    for cell in json.loads(notebook)["cells"]:
        text = "".join(cell["source"])
        if text.startswith("%%writefile "):
            header, source = text.split("\n", 1)
            name = header.removeprefix("%%writefile ")
            assert Path(name).name == name
            (directory / name).write_text(source)
    sys.path.insert(0, str(directory))
    import agent

    layouts = [tuple(bytes.fromhex(layout)) for layout in queries["layouts"]]
    boards, views = {}, {}
    operations = defaultdict(list)
    for op, frame, layout, *arguments in queries["calls"]:
        operations[frame].append((op, layout, arguments))
    current = None
    for frame in range(336, 513, 4):
        for op, level, args in operations[frame]:
            current = level
            if op == "board":
                boards[level] = agent.flower_intercept_board(layouts[level])
            elif op == "walk":
                assert boards[level][0][args[0]] == tuple(map(tuple, args[1]))
            else:
                assert op == "score" and boards[level][1](*args[:-1]).hex() == args[-1]
        touched = {
            level: {i for i, row in enumerate(walks.rows) if row is not None}
            for level, (walks, _) in boards.items()
        }
        views[frame] = current, touched
    assert [len(s) for s in views[512][1].values()] == [31, 31, 58]
    return layouts, views


def render(asset, output):
    imgs = read_tape(asset)
    ledger = json.loads(
        gzip.decompress((HERE.parent / "linux/circuit.json.gz").read_bytes())
    )
    by_frame = {r["frame"]: r for r in ledger["games"]["blarglike"]["turns"]}
    with TemporaryDirectory() as name:
        layouts, views = cell_history(Path(name))
    paper, ink, muted, accent = "#f5f5ef", "#162d31", "#455b5b", "#007c69"
    fonts = {
        s: ImageFont.truetype(
            str(FONTS / ("dm-sans-bold.ttf" if s in (42, 36, 26) else "dm-sans.ttf")), s
        )
        for s in (20, 22, 26, 36, 42)
    }
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "5",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-r",
        "25",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as video:
        for frame in list(range(336, 513, 4)) + [512] * 12:
            current, touched = views[frame]
            selected = touched[current]
            im = Image.new("RGB", (1280, 720), paper)
            draw = ImageDraw.Draw(im)

            def label(x, y, s, txt, color=ink):
                draw.text((x, y), txt, font=fonts[s], fill=color, anchor="lt")

            label(37, 30, 42, "Which maze cells needed a move table?")
            label(
                39,
                88,
                22,
                "Recorded Linux game  /  one picture every 0.2 seconds",
                muted,
            )
            draw.line((38, 133, 1242, 133), fill="#aebdb6", width=2)
            label(38, 155, 26, "Game picture")
            label(781, 155, 26, "Cells used in the latest layout")
            turn = by_frame[frame]
            with Image.open(BytesIO(imgs[turn["image_sha256"]])) as pic:
                im.paste(
                    pic.convert("RGB").resize((704, 440), Image.Resampling.LANCZOS),
                    (38, 204),
                )
            for idx, kind in enumerate(layouts[current]):
                y, x = divmod(idx, 30)
                left, top = 782 + x * 15, 206 + y * 15
                fill = accent if idx in selected else ("#bbc8bd" if kind else "#e3e8df")
                draw.rectangle((left, top, left + 13, top + 13), fill=fill)
            label(
                781,
                519,
                20,
                f"Teal marks {len(selected)} cells used in layout {current + 1}.",
                muted,
            )
            draw.line((782, 562, 1242, 562), fill="#aebdb6", width=2)
            label(782, 582, 20, "Across all layouts seen so far", muted)
            label(781, 620, 36, f"{len(touched) * 600:,} built up front", ink)
            label(
                781,
                668,
                36,
                f"{sum(map(len, touched.values())):,} built on request",
                accent,
            )
            key = turn["params"].get("key", "") if turn["tool"] == "press_key" else ""
            action = {
                "ArrowUp": "Up arrow",
                "ArrowDown": "Down arrow",
                "ArrowRight": "Right arrow",
                "ArrowLeft": "Left arrow",
            }.get(key, key or ("Wait" if turn["tool"] == "skip" else turn["tool"]))
            label(
                38, 665, 22, f"{turn['seconds']:.1f} game seconds   /   {action}", muted
            )
            video.stdin.write(im.tobytes())
        video.stdin.close()
        if video.wait() != 0:
            raise RuntimeError("FFmpeg could not finish the recording")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.asset, args.output)
