"""Cut the original organizer recordings and label the independently counted clears."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from compare import BENCH, HERE, PLACEMENT, ROLES, contents, history, read

INK = "#101418"
WHITE = "#f5f6f3"
SOFT = "#abb9c3"
GOLD = "#ffca6a"
MINT = "#68edbd"
SIZE = 1280, 960
FONTS = BENCH.parent / "site/fonts"


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def label(draw, x, y, value, size=28, color=WHITE, bold=False, anchor="lm"):
    options = dict(font=font(size, bold), anchor=anchor)
    l, t, r, b = draw.textbbox((x, y), value, **options)
    assert l >= 0 and t >= 0 and r < SIZE[0] and b < SIZE[1], (value, l, t, r, b)
    draw.text((x, y), value, fill=color, **options)


def page(title, section, right):
    image = Image.new("RGB", SIZE, INK)
    d = ImageDraw.Draw(image)
    label(d, 60, 49, "SDCP    /    " + section.upper(), 23, MINT, True)
    label(d, 1220, 49, right, 24, SOFT, True, "rm")
    label(d, 58, 117, title, 48, WHITE, True)
    d.line((60, 168, 1220, 168), "#384246", 2)
    return image, d


def crop(files, key):
    raw = files["pictures/" + key + ".jpg"]
    assert sha256(raw).hexdigest() == key
    with Image.open(BytesIO(raw)) as image:
        assert image.size == (848, 720)
        return image.crop((262, 38, 586, 682)).convert("RGB")


def pair(image, d, boards, names):
    for left, board, name, tone in zip((60, 446), boards, names, (GOLD, MINT)):
        label(d, left, 214, name, 28, tone, True)
        image.paste(board, (left, 251))


def introduction():
    old = read(HERE / "replay.json")["archives"]["confirmed/mac-candidate"]
    event, = old["recoveries"]
    files = contents(PLACEMENT / "double-descent/confirmed/mac-candidate.tar.xz")
    assert event["entry_frame"] + 1 == event["decision_frame"] == 2076
    assert old["selected_waits"][0]["decisions"] == 108
    frames = [crop(files, event[k]) for k in ("entry_jpeg", "current_jpeg")]
    image, d = page("I stared at this bar for 21.6 seconds.", "Recorded replay", "103.80 s")
    pair(image, d, frames, ("50 ms earlier", "Decision time"))
    label(d, 834, 308, "Old rule", 26, GOLD, True)
    for i, line in enumerate(("Look for a new piece", "in the top row.")):
        label(d, 834, 368 + i * 43, line, 34, WHITE, True)
    for i, line in enumerate(("By the time I checked,", "it was one row lower.")):
        label(d, 834, 529 + i * 41, line, 30, SOFT)
    label(d, 834, 739, "108", 88, GOLD, True)
    label(d, 834, 820, "decisions spent waiting", 29)
    yield image, 45
    image, d = page("The camera already had the answer.", "Same recorded replay", "103.80 s")
    pair(image, d, frames, ("50 ms earlier", "Decision time"))
    for left, y in ((60, 251), (446, 283)):
        d.rounded_rectangle((left + 91, y - 5, left + 233, y + 40), radius=7, outline=WHITE, width=3)
    label(d, 830, 298, "One picture back", 31, MINT, True)
    for i, line in enumerate(("The bar moved down.", "The pile stayed put.")):
        label(d, 830, 366 + i * 43, line, 32, WHITE)
    label(d, 830, 549, "Previous decision", 25, SOFT)
    label(d, 830, 610, "Wait", 46, GOLD, True)
    label(d, 830, 739, "Revised decision", 25, SOFT)
    label(d, 830, 800, "Rotate", 46, MINT, True)
    yield image, 45


def cameras(case, records):
    sources = []
    for role in ROLES:
        path = HERE / f"{case}-{role}.tar.xz"
        game = records[role]
        assert sha256(path.read_bytes()).hexdigest() == game["archive_sha256"]
        files = contents(path)
        timeline = history(files)
        clears = sorted(c["frame"] for c in game["clears"] if c["verified"] for _ in c["rows"])
        sources.append((files, timeline, clears))
    return sources


def clock(tick):
    return f"{tick // 1200}:{(tick // 20) % 60:02d}.{(tick % 20) * 5:02d}"


def game(case, board, slow):
    sources = cameras(case, board["games"])
    fork = board["first_difference"]
    if slow:
        assert fork["both_taps_seen"]
        first = fork["first_change"]
        steps = {entry["frame"]: entry for entry in fork["pictures"]}
        timeline = range(first - 4, first + 9)
    else:
        timeline = [*range(1, 3596, 30), 3596]
    for tick in timeline:
        stamp = clock(tick) + ("    /    0.1×" if slow else "    /    15×")
        if tick == 3596:
            stamp = "Last recorded picture    /    " + clock(tick)
        heading = "At least six rows clear? Try two taps." if slow else "How many rows can I clear in three minutes?"
        image, d = page(heading, "Practice board " + case.upper(), stamp)
        boards = [crop(files, images[tick]) for files, images, _ in sources]
        pair(image, d, boards, ("Selected player", "Faster drops"))
        if slow:
            label(d, 830, 304, "Top of the piece", 29, SOFT)
            for role, title, y, color in (("previous", "One tap", 450, GOLD),
                                           ("candidate", "Two taps", 698, MINT)):
                top = steps[tick][role]["top"]
                label(d, 830, y, title, 28, color, True)
                label(d, 830, y + 84, "Row " + str(top + 1), 66, WHITE, True)
                left = 60 if role == "previous" else 446
                d.line((left + 326, 253 + 32 * top, left + 356, 253 + 32 * top), color, 5)
            yield image, 5 if tick < first + 8 else 18
        else:
            label(d, 830, 304, "Rows cleared", 32, WHITE, True)
            for (_, _, rows), role, y, color in zip(sources, ("Selected", "Trial"), (431, 682), (GOLD, MINT)):
                label(d, 830, y, role, 27, SOFT, True)
                label(d, 830, y + 92, str(bisect_right(rows, tick)), 90, color, True)
            d.rectangle((60, 922, 1220, 929), "#334343")
            d.rectangle((60, 922, 60 + 1160 * tick / 3596, 929), MINT)
            if tick == 3596:
                label(d, 828, 847, "Trial reached the last clear", 25, SOFT)
                lead = board["seconds_ahead_by_clear_number"][-1]
                label(d, 828, 885, f"{lead:.1f} seconds sooner", 29, MINT, True)
            yield image, 26 if tick == 3596 else 1


def summary(report):
    image, d = page("Every clear came sooner. Still a tie.", "Three minutes per game", "Rows counted from pictures")
    for x, value, color in ((64, "Practice", SOFT), (790, "Selected", GOLD), (1130, "Trial", MINT)):
        label(d, x, 253, value, 32, color, True, "lm" if x == 64 else "rm")
    for y, (case, board) in zip((367, 493), report["boards"].items(), strict=True):
        label(d, 64, y, f"Board {case.upper()}", 42, WHITE, True)
        for x, role in zip((790, 1130), ROLES):
            label(d, x, y, str(board["games"][role]["rows"]), 56, WHITE, True, "rm")
    d.line((60, 585, 1220, 585), "#485353", 2)
    label(d, 64, 673, "Total rows", 47, WHITE, True)
    for x, role, color in zip((790, 1130), ROLES, (GOLD, MINT)):
        label(d, x, 673, str(report["total_rows"][role]), 78, color, True, "rm")
    pieces = [sum(b["games"][r]["ending_pile"]["pieces_placed"] for b in report["boards"].values()) for r in ROLES]
    line = f"{pieces[0]} pieces vs. {pieces[1]}. I scored zero extra rows."
    label(d, 64, 834, line, 42, WHITE, True)
    label(d, 64, 901, "External practice   /   github.com/lucronn/sdcp/issues/332", 25, SOFT)
    yield image, 55


def scenes(report):
    yield from introduction()
    case = next(k for k, v in report["boards"].items() if v["first_difference"]["both_taps_seen"])
    yield from game(case, report["boards"][case], True)
    for case, pair_result in report["boards"].items():
        yield from game(case, pair_result, False)
    yield from summary(report)


def render(path):
    report = read(HERE / "results.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x960",
            "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
            "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)]
    count = 0
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for image, duration in scenes(report):
            data = image.tobytes()
            for _ in range(duration):
                encoder.stdin.write(data)
            count += duration
    if encoder.returncode:
        raise RuntimeError("Could not encode the comparison")
    print(count, count / 10, sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    render(cli.parse_args().path)
