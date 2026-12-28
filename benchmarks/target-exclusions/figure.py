"""Render two synchronized views from the verified browser comparison."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import browser


def photograph(folder, packets, frame):
    seconds, key = packets[(frame - 1) // 4]["recent"][(frame - 1) % 4]
    jpeg = (folder / "game/pictures" / (key + ".jpg")).read_bytes()
    if seconds != frame / 20 or sha256(jpeg).hexdigest() != key:
        raise ValueError(f"Camera or clock mismatch at frame {frame}")
    with Image.open(BytesIO(jpeg)) as image:
        if image.size != (640, 400):
            raise ValueError("Expected a 640 × 400 camera")
        return image.convert("RGB")


def recording(benchmarks, before, after):
    game, ref = browser.load(benchmarks)
    report = ref.read(after / "comparison.json")
    old, revised = report["control"], report["candidate"]
    if not (report["game"] == "aim" and report["eligible"] and report["passed"]
            and report["description"] == game.GAMES["aim"]["description"]
            and old["notebook"] == browser.PARENT and revised["notebook"] != browser.PARENT
            and all(old[k] == revised[k] for k in ("browser", "seed", "seconds", "first_picture"))
            and old["control_stayed_on_title"] and revised["opening"]["verified"]
            and revised["verified"] == len(revised["shots"]) == 14
            and revised["opening"]["request"] == report["first_changed_reply"] == report["matching_pictures"]):
        raise ValueError("Expected a verified title-screen control and fourteen successful shots")

    shot = revised["shots"][-1]
    frames = shot["request"], revised["pictures"]
    rows = []
    for folder, result in ((before, old), (after, revised)):
        measured, _, packets = browser.measure(game, ref, folder)
        if measured != result or not measured["recording_valid"]:
            raise ValueError("Comparison differs from the recorded browser game")
        if any(key != browser.TITLE for packet in packets[:report["matching_pictures"] // 4]
               for _, key in packet["recent"]):
            raise ValueError("Different pictures before the first changed reply")
        rows.append([photograph(folder, packets, f) for f in frames])
    active, settled = rows[1]
    if (game.aim_center(active) != shot["target"] or game.aim_lamps(active) != "H" * 13
            or game.aim_lamps(settled) != "H" * 14):
        raise ValueError("Last shot and score lights do not match the two selected frames")
    return report, frames, rows


def sheet(fonts, report, frames, views):
    page = Image.new("RGB", (1520, 808), "white")
    draw = ImageDraw.Draw(page)
    ink, muted, accent = "#14263b", "#475b70", "#204fa3"
    title = ImageFont.truetype(fonts / "barlow-semibold.ttf", 52)
    heading = ImageFont.truetype(fonts / "barlow-semibold.ttf", 34)
    clock = ImageFont.truetype(fonts / "barlow-semibold.ttf", 30)
    label = ImageFont.truetype(fonts / "dm-sans.ttf", 23)
    draw.text((44, 52), report["description"], ink, title, anchor="lm")
    draw.line((44, 100, 1476, 100), "#ccd5df", width=2)
    for frame, y, name in zip(frames, (174, 598), ("Full frame", "Top crop"), strict=True):
        draw.text((44, y + 21), f"{frame / 20:.2f} s", ink, clock, anchor="lm")
        draw.text((44, y + 58), name, muted, label, anchor="lm")

    for x, name, color, result, images in (
        (172, "Previous player", ink, report["control"], views[0]),
        (836, "Revised player", accent, report["candidate"], views[1]),
    ):
        draw.text((x, 136), name, color, heading, anchor="lm")
        page.paste(images[0], (x, 174))
        page.paste(images[1].crop((0, 0, 640, 112)), (x, 598))
        shots = len(result["shots"])
        draw.text((x, 754), f"{result['verified']} hits in {shots} shots", color, heading, anchor="lm")
    draw.text((44, 754), "30 s total", muted, label, anchor="lm")
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("benchmarks", "before", "after", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report, frames, views = recording(args.benchmarks, args.before, args.after)
    page = sheet(args.benchmarks.parent / "site/fonts", report, frames, views)
    with args.output.open("xb") as out:
        page.save(out, format="PNG")
    print(f"Frames {frames[0]} and {frames[1]} at 20 Hz, {page.width} × {page.height} px")


if __name__ == "__main__":
    main()
