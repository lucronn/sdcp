"""Show the exact camera lag, the next visible column, and the three final boards."""

import argparse
from functools import lru_cache
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from film import canvas, picture, words
from audit import Camera, Episode, read
from PIL import Image

ROLES = ("release", "candidate", "revised")
NAMES = {
    "release": "Released player",
    "candidate": "Two-key trial",
    "revised": "Counts pending shifts",
}
COLORS = {"release": "#f1bd76", "candidate": "#a3b0bc", "revised": "#75dbc6"}


def action(row):
    if row["tool"] == "sequence":
        keys = [
            k.removeprefix("Arrow")
            for step in row["params"]["steps"]
            for k in step["keys"]
        ]
        return " + ".join(keys)
    if row["tool"] == "skip":
        return "Wait"
    return row["params"].get("key", row["tool"]).removeprefix("Arrow")


def main(output):
    scores = read(ROOT / "results.json")["games"]
    layouts = read(ROOT.parents[1] / "cameras.json")
    ids = read(ROOT / "notebooks.json")

    @lru_cache(maxsize=None)
    def episode(board, role):
        folder = ROOT if role == "revised" or board == "d" else ROOT.parent
        return Episode(folder / f"{board}-{role}", ids[role], seconds=60)

    eps = {r: episode("a", r) for r in ROLES}
    cams = {r: Camera(e, layouts["A"]) for r, e in eps.items()}
    turns = {r: {t["frame"]: t for t in e.rows} for r, e in eps.items()}
    x, y, pitch = layouts["A"]["first_center_and_pitch"]

    def scene(frame):
        im, d = canvas(
            "One extra Right",
            "All three players are steering the same bar. Columns are counted from the left.",
        )
        positions = {r: cams[r].top_piece(frame) for r in ROLES}
        tops = [p["top"] for p in positions.values() if p]
        top = max(
            y - pitch // 2, y + ((min(tops) if tops else 13) - 3) * pitch - pitch // 2
        )
        for j, r in enumerate(ROLES):
            left = 35 + 346 * j
            words(d, (left, 133), NAMES[r], 25, COLORS[r], True)
            pos = positions[r]
            box = (x - pitch // 2, top, x + 9 * pitch + pitch // 2, top + 8 * pitch)
            cut = (
                picture(eps[r], frame)
                .crop(box)
                .resize((322, 258), Image.Resampling.NEAREST)
            )
            im.paste(cut, (left, 201))
            words(
                d, (left, 482), "Request   " + action(turns[r][frame - frame % 4]), 24
            )
            if pos:
                words(d, (left, 530), f"Left edge   column {pos['left'] + 1}", 22)
        at = (
            "The last Right is still on its way to the screen."
            if frame == 124
            else f"Game clock   {frame / 20:.2f} seconds"
        )
        words(d, (35, 612), at, 23, "#bbcad2")
        return im

    def final():
        im, d = canvas(
            "Rows cleared in 60 seconds",
            "Final counters from the original games. Board A was used to diagnose the extra Right.",
        )
        offsets = {r: 210 + j * 282 for j, r in enumerate(ROLES)}
        for r, xpos in offsets.items():
            words(d, (xpos, 161), NAMES[r], 22, COLORS[r], True)
        for i, b in enumerate("acd"):
            top = 218 + 125 * i
            words(d, (35, top + 23), "Board " + b.upper(), 25, bold=True)
            for r, xpos in offsets.items():
                if r not in scores[b]:
                    words(d, (xpos + 30, top + 23), "No trial", 19, "#bbcad2")
                    continue
                ep = episode(b, r)
                img = picture(ep, max(ep.by_frame))
                center = img.width // 2
                # The original red score and blue line counter are both visible.
                hud = img.crop((center - 252, 285, center - 29, 385))
                im.paste(hud, (xpos, top + 12))
        return im

    fps = 20
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1088x672",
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
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as writer:

        def show(im, repeat):
            raw = im.tobytes()
            for _ in range(repeat):
                writer.stdin.write(raw)

        scene(132).save(ROOT / "extra-column.png")
        show(scene(112), 24)
        for f in range(113, 169):
            show(scene(f), 40 if f == 124 else 2)
        end = final()
        end.save(ROOT / "final-counters.png")
        show(end, 85)
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    main(cli.parse_args().output)
