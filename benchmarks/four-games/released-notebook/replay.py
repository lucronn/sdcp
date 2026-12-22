"""Check a captured four-game circuit against the release, then render the original pictures."""

import argparse
import hashlib
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "crate-pushing/goal-check"))
from roster import GAMES, compare_circuits, read_circuit

BASELINE = BENCH / "pictured-minefield/pennant-portability/stock"
NAMES = {
    "off_line": "Off Line",
    "blarglike": "Blarglike",
    "cavebots": "Cavebots",
    "asteroid_capitalist": "Asteroid Capitalist",
}
NOTEBOOK = "1ef209720d080ad40417d3b725c5dee40c0b1d09b9a298d9bf0a875dc50c5499"
SIZE = (1440, 1032)
FPS = 20


def verified_frames(evidence):
    baseline = read_circuit(BASELINE, NOTEBOOK)
    fresh = read_circuit(evidence, NOTEBOOK)
    comparison = compare_circuits(baseline, fresh)
    packets = iter(json.loads((evidence / "pictures.json").read_bytes()))
    frames = {}
    for game in GAMES:
        images = []
        for turn, receipt in fresh[game][0].items():
            packet = next(packets)
            assert packet["frame"] == turn and packet["image"] == receipt["image_sha256"]
            assert packet["recent"][-1] == [packet["seconds"], packet["image"]]
            for seconds, key in packet["recent"]:
                assert seconds == (len(images) + 1) / FPS
                images.append(key)
        assert len(images) == 596
        frames[game] = images
    assert next(packets, None) is None
    unique = {key for film in frames.values() for key in film}
    for key in unique:
        assert len(key) == 64 and all(c in "0123456789abcdef" for c in key)
        assert hashlib.sha256((evidence / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key
    return comparison, frames, len(unique)


@lru_cache
def font(size, bold=True):
    name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(BENCH.parent / "site/fonts" / name), size)


def outcome(score):
    value, unit = score["value"], score["unit"]
    if value is None:
        return "No confirmed reading"
    if unit == "dollars":
        return f"${value:,.0f} earned"
    prefix = "At least " if score["lower_bound"] else ""
    return f"{prefix}{value:,.0f} {unit}"


def pictured_readings(evidence):
    """Use the last delivered decision picture and count purchases only after confirmation."""
    episodes = json.loads((evidence / "practice.json").read_bytes())["episodes"]
    cave = next(row for row in episodes if row["game"] == "cavebots")
    purchases = [event["observed_frame"] for event in cave.get("cave_builds", {}).get("verified", [])
                 if event["recipe"] == "power"]
    readings = {}
    for game, (turns, _) in read_circuit(evidence, NOTEBOOK).items():
        labels = {}
        for tick, row in turns.items():
            if game == "off_line" and row.get("race_screen") == "racing" and row.get("race_score") is not None:
                labels[tick] = f"{row['race_score']} points"
            elif game == "blarglike" and row.get("hud"):
                labels[tick] = f"Floor {row['hud']['floor']}  ·  {row['hud']['score']} points"
            elif game == "cavebots" and row.get("cave_scene") == "battle":
                count = sum(frame <= tick for frame in purchases)
                labels[tick] = "Battle" if not count else f"{count} generator{'s' if count > 1 else ''} bought"
            elif game == "asteroid_capitalist" and row.get("cash") is not None:
                labels[tick] = f"${row['cash']:,}"
        readings[game] = labels
    return readings


def draw_movie(evidence, frames, comparison, path):
    @lru_cache(maxsize=24)
    def picture(key):
        with Image.open(evidence / "pictures" / (key + ".jpg")) as original:
            return ImageOps.contain(original.convert("RGB"), (684, 422), Image.Resampling.LANCZOS)

    background, white, muted = "#101a27", "#f1f5f9", "#aec3d4"
    base = Image.new("RGB", SIZE, background)
    labels = ImageDraw.Draw(base)
    labels.text((26, 12), "One notebook, four games", font=font(42), fill=white)
    readings = pictured_readings(evidence)
    slots = []
    for i, game in enumerate(GAMES):
        x, y = 26 + (i % 2) * 704, 86 + (i // 2) * 465
        labels.text((x, y), NAMES[game], font=font(25), fill=muted)
        slots.append((x, y + 35))

    args = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for index, keys in enumerate(zip(*(frames[g] for g in GAMES), strict=True), start=1):
            frame = base.copy()
            pen = ImageDraw.Draw(frame)
            pen.text((1410, 31), f"Game time   {index/FPS:05.2f} s",
                     font=font(24), fill=muted, anchor="ra")
            prior_turn = index - index % 4
            for game, key, (x, y) in zip(GAMES, keys, slots, strict=True):
                image = picture(key)
                frame.paste(image, (x + (684 - image.width) // 2, y + (422 - image.height) // 2))
                pen.text((x + 678, y - 34), readings[game].get(prior_turn, ""),
                         font=font(23), fill=white, anchor="ra")
            encoder.stdin.write(frame.tobytes())
        card = Image.new("RGB", SIZE, background)
        pen = ImageDraw.Draw(card)
        pen.text((96, 104), "After 30 seconds per game", font=font(60), fill=white)
        for i, game in enumerate(GAMES):
            y = 294 + i * 108
            pen.text((100, y), NAMES[game], font=font(39, False), fill=muted)
            pen.text((1340, y), outcome(comparison[game]["trial"]),
                     font=font(42), fill=white, anchor="ra")
        pen.text((100, 835), "Results observed in local competition practice.",
                 font=font(29, False), fill=muted)
        end = card.tobytes()
        for _ in range(4 * FPS):
            encoder.stdin.write(end)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The video encoder failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, help="Extracted circuit evidence directory")
    parser.add_argument("--movie", type=Path)
    parser.add_argument("--write-results", action="store_true")
    args = parser.parse_args()
    comparison, frames, unique = verified_frames(args.evidence)
    results = dict(notebook_sha256=NOTEBOOK, fps=FPS, distinct_jpegs=unique,
                   picture_slots=sum(map(len, frames.values())), games=comparison)
    if args.write_results:
        (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    else:
        assert results == json.loads((HERE / "results.json").read_bytes())
    if args.movie:
        draw_movie(args.evidence, frames, comparison, args.movie)
    print(f"Verified {results['picture_slots']} original picture slots across four games.")
