"""Render the actual turn, the two-minute outcomes and all eight fresh roads."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from road_results import HERE, ROLES, read, unpack_archive
from corner_replay import Camera, GREEN, INK, MUTED, PANELS, canvas, encode, text

TITLES = ("Selected driver", "Fractional health reader")


def crashes(row):
    n = len(row["crash_frames"])
    return f"{n} crash" if n == 1 else f"{n} crashes"


def controls(keys):
    def fmt(step):
        return "+".join(k.removeprefix("Arrow") for k in step) if step else "Coast"

    return "   ".join(map(fmt, keys))


def summary_frames(cams, row, title):
    img, draw = canvas(
        title, "Game clock 120 seconds    /    Points earned across every life"
    )
    for x, label, cam, role in zip(PANELS, TITLES, cams, ROLES):
        v = row[role]
        text(draw, x, 151, label, 29, INK, True)
        img.paste(cam.at(max(cam.frames), 363), (x, 200))
        text(
            draw,
            x,
            585,
            f"{v['total']} points   /   {crashes(v)}",
            31,
            GREEN,
            True,
        )
        text(draw, x, 645, f"Best single life   {v['best']}", 22, MUTED)
    return img


def turn(cams, row, title, hold):
    event = row["first_turn"]
    stamp = event["frame"]
    actual = event["crossed"]["release_trial"]["readings"]
    car = next((d for d in reversed(actual) if d["binary"] and d["fractional"]), None)
    for t in range(stamp - 12, stamp + 21):
        img, draw = canvas(
            title,
            f"Practice road {row['seed']}    /    Race clock {t / 20:.2f} s    /    Slow motion",
        )
        for i, (x, camera, label, role) in enumerate(zip(PANELS, cams, TITLES, ROLES)):
            text(draw, x, 148, label, 30, INK, True)
            img.paste(camera.at(t, 354), (x, 201))
            if t == stamp and car:
                cx, cy = car["binary"][:2]
                raw = camera.at(t, 256)
                cut = raw.crop((cx - 14, cy - 14, cx + 14, cy + 14)).resize(
                    (140, 140), Image.Resampling.NEAREST
                )
                img.paste(cut, (x + 378, 202))
                text(draw, x + 378, 357, "Car detail", 20, MUTED)
                fill = car["fractional" if i else "binary"][2]
                text(draw, x + 378, 394, f"{fill:.1%}", 32, GREEN, True)
                text(draw, x + 378, 440, "read as filled", 16, MUTED)
            text(
                draw,
                x,
                585,
                controls(event["accepted"][role]),
                25,
                GREEN if i else INK,
                True,
            )
        text(
            draw,
            44,
            652,
            f"Keys chosen at {stamp / 20:.2f} s. Each lasts 50 ms.",
            24,
            MUTED,
        )
        yield img, hold if t == stamp else 2


def split_readings(archives, work):
    road = "corner2"
    parts = []
    for name, label in (
        ("detour-budget", "How far to leave the stripe"),
        ("pickup-value", "How much a pickup is worth"),
    ):
        study = HERE.parent / ("fractional-" + name)
        data = read(study / "measurements.json")
        row = data["attempts"][data["chosen"]]
        entry = read(study / "archives.json")[data["chosen"]][road]
        folder = work / name
        unpack_archive(entry, archives / entry["asset"], folder)
        parts.append((label, row, Camera(folder / (road + "-trial"))))
    for stamp in (308, 396):
        for tick in range(stamp - 6, stamp + 11):
            img, draw = canvas(
                "Give each driver just one new reading",
                f"Same road    /    Race clock {tick / 20:.2f} s    /    Independent Ubuntu runs",
            )
            for x, (label, row, cam) in zip(PANELS, parts):
                text(draw, x, 150, label, 28, INK, True)
                img.paste(cam.at(tick, 353), (x, 204))
                keys = row["checkpoints"]["trial"][str(stamp)]["keys"]
                text(draw, x, 586, controls(keys), 26, GREEN, True)
            text(
                draw,
                44,
                653,
                f"Actual keys accepted at {stamp / 20:.2f} seconds.",
                24,
                MUTED,
            )
            yield img, 15 if tick == stamp else 2
    img, draw = canvas(
        "Two-minute scores with each reading",
        "Both drivers chose every move for two minutes on the same practice road.",
    )
    for x, (label, row, cam) in zip(PANELS, parts):
        trial = row["trial"]
        text(draw, x, 150, label, 28, INK, True)
        img.paste(cam.at(max(cam.frames), 353), (x, 204))
        text(draw, x, 579, f"{trial['total']} total points", 31, GREEN, True)
        text(
            draw,
            x,
            638,
            f"{crashes(trial)}    /    Best life {trial['best']}",
            24,
            MUTED,
        )
    yield img, 49


def shots(archives, work):
    data = read(HERE / "measurements.json")
    q = data["qualification"]
    manifest = read(HERE / "archives.json")
    fresh = list(read(HERE / "courses.json")["unseen"])

    def row(n):
        return data["attempts"][q["chosen"][n]][n]

    def cameras(n):
        folder = work / n
        if not folder.is_dir():
            e = manifest[q["chosen"][n]][n]
            unpack_archive(e, archives / e["asset"], folder)
        return [Camera(folder / (n + "-" + role)) for role in ROLES]

    target = row("corner2")
    cams = cameras("corner2")
    if target["eligible"] and target["first_turn"]:
        yield from turn(cams, target, "Let the driver read its own health", 23)
    yield summary_frames(cams, target, "What happened on the five-crash road"), 45
    yield from split_readings(archives, work)
    changed = [n for n in fresh if row(n)["eligible"] and row(n)["first_turn"]]
    if changed:

        def driving_change(name):
            delta = q["deltas"][name]
            return (-delta["crashes"], delta["best"], delta["total"])

        extremes = dict.fromkeys(
            (max(changed, key=driving_change), min(changed, key=driving_change))
        )
        for n in extremes:
            r = row(n)
            pair = cameras(n)
            delta = q["deltas"][n]
            heading = (
                "A fresh road where the crash disappeared"
                if delta["crashes"] < 0
                else "A new crash on a previously clean road"
                if delta["crashes"] > 0 and not r["release"]["crash_frames"]
                else "Steering on a fresh road"
            )
            yield from turn(pair, r, heading, 17)
            yield summary_frames(pair, r, f"Both finishes on road {r['seed']}"), 34
    img, draw = canvas(
        "Every new practice road",
        "Two minutes each    /    Total points across all lives    /    Crashes in parentheses",
    )
    for x, label in (
        (53, "Road"),
        (332, "Selected driver"),
        (680, "Fractional reader"),
        (1040, "Change"),
    ):
        text(draw, x, 154, label, 24, MUTED, True)
    for i, n in enumerate(fresh):
        r = row(n)
        y = 210 + i * 53
        a, b = (r[t] for t in ROLES)
        text(draw, 53, y, str(r["seed"]), 25, INK)
        text(draw, 332, y, f"{a['total']}  ({len(a['crash_frames'])})", 25, INK)
        text(draw, 680, y, f"{b['total']}  ({len(b['crash_frames'])})", 25, INK, True)
        text(
            draw,
            1040,
            y,
            f"{b['total'] - a['total']:+d}",
            25,
            GREEN if b["total"] > a["total"] else INK,
        )
    totals = [sum(row(n)[role]["total"] for n in fresh) for role in ROLES]
    text(
        draw,
        53,
        655,
        f"Eight-road total     {totals[0]:,} vs {totals[1]:,}",
        24,
        GREEN,
        True,
    )
    yield img, 65


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("archives", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        encode(args.output, shots(args.archives.resolve(), Path(tmp)))
