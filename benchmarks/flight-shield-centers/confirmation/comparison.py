"""Show the two photographed flights around the first different input on each seed."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from movie import GOLD, GREY, LIME, WHITE, label, page

ARMS = ("parent", "candidate")
MOVES = {"a": "left", "d": "right", "w": "up", "s": "down"}


def screens(root, turns, meta, index, frame, trial_name="Shield recheck", *, final=False):
    seconds = frame / 20
    card, draw = page(f"Flight {index}    /    {seconds:.1f} seconds")
    for arm, name, x in (
        ("parent", "Installed player", 48),
        ("candidate", trial_name, 658),
    ):
        row = turns[arm].get(frame)
        label(draw, (x, 189), name, 30, WHITE, bold=True)
        if row is None:
            label(draw, (x, 342), "No picture on this turn", 27, GREY)
            continue
        with Image.open(root / "pictures" / (row["image_sha256"] + ".jpg")) as photo:
            photo.thumbnail((574, 358), Image.Resampling.LANCZOS)
            card.paste(photo, (x, 240))
        if final:
            text = f"${meta[arm + '_cash']:,} earned    /    {meta[arm + '_ships']} ships left"
        else:
            steps = row["params"].get("steps", [])
            keys = steps[-1].get("keys", []) if steps else []
            text = "Move    " + (" + ".join(MOVES[k] for k in keys) if keys else "none")
        label(draw, (x, 621), text, 26, LIME if arm == "candidate" else GREY, bold=True)
    if final:
        note = (
            "End of this flight. Earnings were checked across the game's HUD readings."
        )
    elif meta["first_change"] and frame == meta["first_change"]["frame"]:
        note = "First different controls. Both players saw this picture."
    elif meta["first_change"]:
        note = f"First different input at {meta['first_change']['seconds']:.1f} s. Showing five original pictures per second."
    else:
        note = "Closing seconds. Showing five original pictures per second."
    label(draw, (48, 679), note, 20, GREY)
    return card


def summary(result, trial_name="Shield recheck"):
    deltas = [row["candidate_cash"] - row["parent_cash"] for row in result["pairs"]]
    count = len(deltas)
    count_label = {2: "two", 4: "four"}.get(count, str(count))
    card, draw = page(f"{count_label.capitalize()} new seeds")
    wins, ties, losses = sum(d > 0 for d in deltas), deltas.count(0), sum(d < 0 for d in deltas)
    label(
        draw,
        (48, 197),
        "The installed player earned more on every course." if losses == count
        else f"The trial earned more on {wins}, tied on {ties} and earned less on {losses}.",
        29,
        GOLD,
    )
    for x, title in ((48, "Player"), (650, "Game dollars"), (975, "Ships left")):
        label(draw, (x, 294), title, 25, GREY)
    for y, arm, name in (
        (368, "parent", "Installed player"),
        (478, "candidate", trial_name),
    ):
        label(draw, (48, y), name, 44, bold=True)
        label(draw, (650, y), f"${result['total_cash'][arm]:,}", 46, bold=True)
        label(draw, (975, y), str(result["total_ships"][arm]), 46, bold=True)
    label(
        draw,
        (48, 659),
        f"Combined HUD-confirmed earnings and remaining ships from {count_label} 90-second practice flights per player.",
        22,
        GREY,
    )
    return card


def render(archive, path, study=HERE, trial_name="Shield recheck"):
    result = json.loads((study / "results.json").read_bytes())
    frozen = json.loads((study / "freeze.json").read_bytes())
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
        "1280x720",
        "-framerate",
        "5",
        "-i",
        "-",
        "-vf",
        "fps=25",
        "-c:v",
        "libx264",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with (
        TemporaryDirectory() as directory,
        tarfile.open(archive, "r:gz") as bundle,
        subprocess.Popen(cmd, stdin=subprocess.PIPE) as ffmpeg,
    ):
        root = Path(directory)
        bundle.extractall(root, filter="data")
        for i, (order, pair) in enumerate(
            zip(frozen["order"], result["pairs"], strict=True), 1
        ):
            group = order[0]
            turns = {}
            for arm in ARMS:
                with (
                    root / "cases" / (group + "-" + arm) / "turns.jsonl"
                ).open() as log:
                    turns[arm] = {r["frame"]: r for r in map(json.loads, log)}
            end = min(max(t) for t in turns.values())
            change = pair["first_change"]
            count = 15 if change else 20
            start = max(4, min(change["frame"] - 20, end - 56)) if change else end - 76
            for frame in range(start, start + count * 4, 4):
                image = screens(root, turns, pair, i, frame, trial_name).tobytes()
                ffmpeg.stdin.write(image)
                if change and frame == change["frame"]:
                    for _ in range(5):
                        ffmpeg.stdin.write(image)
            last = screens(root, turns, pair, i, end, trial_name, final=True).tobytes()
            for _ in range(10):
                ffmpeg.stdin.write(last)
        last = summary(result, trial_name).tobytes()
        for _ in range(20):
            ffmpeg.stdin.write(last)
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("FFmpeg failed to encode the comparison")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--study", type=Path, default=HERE)
    parser.add_argument("--trial-name", default="Shield recheck")
    args = parser.parse_args()
    render(args.archive, args.output, args.study, args.trial_name)
