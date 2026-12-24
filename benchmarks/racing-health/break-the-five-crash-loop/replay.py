"""Show the scheduled escape, original camera outcomes and every fresh-road score."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw

from measure import HERE, ROLES, read, unpack_archive
from corner_replay import PANELS, Camera, GREEN, INK, MUTED, canvas, encode, text

NAMES = ("Selected driver", "Earlier turn")
ACCENT = "#a2491f"


def result(row):
    if row["cards"]:
        return row["crash_frames"][0], row["cards"][0]
    return 2400, row["final"]


def host_chapters(archives, work, ubuntu_cam, ubuntu_entry):
    from mac_evidence import restore

    mac = read(HERE / "mac-evidence.json")
    folder = work / "mac"
    unpack_archive(mac["archive"], archives / mac["archive"]["asset"], folder)
    restore(folder, work / "corner2", ubuntu_entry)
    other = Camera(folder / "corner2-release")
    exchange = mac["pictured_reply_exchange"]
    tick = exchange["first_different_request"]
    for t in range(tick - 11, tick + 13):
        img, d = canvas(
            "Same road. Same driver. Opposite turns.",
            f"Game clock {t / 20:.2f} s    /    Both notebooks made the same first {exchange['prior_matching_decisions']} moves",
        )
        for x, cam, host, label in zip(
            PANELS, (ubuntu_cam, other), ("ubuntu", "mac"), ("Ubuntu", "Mac")
        ):
            text(d, x, 150, label, 30, INK, True)
            img.paste(cam.at(t, 365), (x, 203))
            first = exchange["actions"][host]["own"][1]["steps"][0]
            text(
                d,
                x,
                591,
                first["keys"][0].removeprefix("Arrow")
                + f" for {first['duration_frames'] * 50} ms",
                29,
                GREEN,
                True,
            )
        text(d, 43, 652, "Commands shown were chosen at 19.80 seconds.", 24, MUTED)
        yield img, 22 if t == tick else 2
    with Image.open(HERE / "first-turn/eleven-pixels.png") as img:
        yield img.convert("RGB"), 65
    experiment = HERE / "first-turn"
    measured = read(experiment / "measured-turn.json")
    chosen = measured["selected_attempts"]["mac-turn"]
    live = measured["attempts"][chosen]
    group = chosen.split("-", 1)[0]
    entry = read(experiment / "archives.json")[group]["mac-turn"]
    native = work / "one-move"
    unpack_archive(entry, archives / entry["asset"], native)
    action_cam = Camera(native / "corner2-player")
    img, d = canvas(
        "One right turn in a live Ubuntu race",
        "At 19.80 s the second driver takes the Mac turn once. It chooses every later move itself.",
    )
    for x, cam, r, label in zip(
        PANELS,
        (ubuntu_cam, action_cam),
        (measured["original"], live),
        ("Selected driver", "One changed move"),
    ):
        text(d, x, 151, label, 28, INK, True)
        end, points = result(r)
        img.paste(cam.at(min(end, max(cam.frames)), 353), (x, 202))
        text(
            d,
            x,
            579,
            f"First life: {points} points at {end / 20:.2f} s",
            26,
            GREEN,
            True,
        )
        n = len(r["crash_frames"])
        text(
            d,
            x,
            631,
            f"{r['total']} points across all lives   /   {n} crashes",
            21,
            MUTED,
        )
    if not live["eligible"]:
        text(
            d,
            44,
            673,
            "This comparison missed the registered clock or camera check.",
            18,
            ACCENT,
        )
    yield img, 62


def shots(archives, work):
    report = read(HERE / "measurements.json")
    verdict = report["qualification"]
    manifest = read(HERE / "archives.json")
    courses = read(HERE / "courses.json")

    def lookup(n):
        group = verdict["chosen"][n]
        return report["attempts"][group][n], manifest[group][n]

    def cameras(name):
        row, entry = lookup(name)
        folder = work / name
        unpack_archive(entry, archives / entry["asset"], folder)
        return row, [Camera(folder / (name + "-" + r)) for r in ROLES]

    row, cams = cameras("corner2")
    yield from host_chapters(archives, work, cams[0], lookup("corner2")[1])
    first = row["camera"]["first_different_request"]
    if not row["eligible"] or first != 428:
        raise ValueError(
            "The target cameras did not establish the registered earlier turn"
        )
    event = row["events"]["trial"][0]
    assert (
        event["ordinary_keys"] == [["ArrowDown"]] * 4
        and event["changed_keys"] == [["ArrowRight"]] + [["ArrowDown"]] * 3
    )
    impact = row["release"]["crash_frames"][0]
    for tick in range(first - 12, impact + 14):
        img, draw = canvas(
            "Can one earlier turn break five crashes?",
            f"Road {row['seed']}    /    Race clock {tick / 20:.2f} s    /    Slow motion",
        )
        for i, (x, cam, label) in enumerate(zip(PANELS, cams, NAMES)):
            text(draw, x, 150, label, 29, INK, True)
            img.paste(cam.at(tick, 365), (x, 203))
            if tick == first:
                cx, cy = event["car"][:2]
                cut = (cx - 36, cy - 42, cx + 28, cy + 22)
                detail = cam.at(tick, 256).crop(cut)
                marked = ImageDraw.Draw(detail)
                left, top = cut[:2]
                for l, t, r, b in event["orange"]:
                    if l < cx and t < cy and r > cx - 12 and b > cy - 38:
                        marked.rectangle(
                            (l - left - 1, t - top - 1, r - left + 1, b - top + 1),
                            outline="#ffe867",
                        )
                marked.rectangle(
                    (cx - left - 9, cy - top - 9, cx - left + 9, cy - top + 9),
                    outline="white",
                )
                img.paste(
                    detail.resize((159, 159), Image.Resampling.NEAREST), (x + 386, 205)
                )
                text(draw, x + 386, 380, "Orange square", 18, MUTED)
                text(draw, x + 386, 405, "Car below", 18, MUTED)
            keys = (event["ordinary_keys"], event["changed_keys"])[i]
            text(
                draw,
                x,
                592,
                "   ".join(k[0].removeprefix("Arrow") for k in keys),
                26,
                GREEN if i else INK,
                True,
            )
        text(
            draw,
            44,
            656,
            "Moves chosen at 21.40 s. The game schedules each key for 50 ms.",
            23,
            MUTED,
        )
        yield img, 30 if tick == first else 2
    img, draw = canvas(
        "What happened on the first life",
        "Both cameras stop at their own first crash or the two-minute finish.",
    )
    for x, cam, role, label in zip(PANELS, cams, ROLES, NAMES):
        end, points = result(row[role])
        text(draw, x, 150, label, 29, INK, True)
        img.paste(cam.at(min(end, max(cam.frames)), 362), (x, 203))
        text(draw, x, 594, f"{points} points   /   {end / 20:.2f} s", 32, GREEN, True)
    yield img, 46
    img, draw = canvas(
        "Every crash over two minutes",
        "Each dot is the first camera frame showing the restart screen.",
    )
    for i, (role, label) in enumerate(zip(ROLES, NAMES)):
        y = 225 + i * 170
        lives = row[role]
        n = len(lives["crash_frames"])
        text(draw, 46, y - 22, label, 25, INK, True)
        text(draw, 46, y + 16, f"{n} crashes", 22, MUTED)
        draw.line((282, y + 8, 1199, y + 8), fill="#aebbb2", width=3)
        for t in lives["crash_frames"]:
            x = 282 + round(917 * t / 2400)
            draw.ellipse((x - 6, y + 2, x + 6, y + 14), fill=ACCENT)
        text(draw, 282, y + 33, "0 s", 18, MUTED)
        text(draw, 1144, y + 33, "120 s", 18, MUTED)
    text(draw, 47, 593, "Best life", 25, MUTED)
    text(
        draw,
        262,
        591,
        f"{row['release']['best']} points  /  {row['trial']['best']} points",
        29,
        GREEN,
        True,
    )
    text(
        draw,
        47,
        651,
        f"Across all lives: {row['release']['total']} points for the selected driver, {row['trial']['total']} for the earlier turn.",
        22,
        MUTED,
    )
    yield img, 50
    changed = verdict["fresh_changed"]
    if changed:
        # Show the largest absolute change in crash count, then in best-life score.
        def difference(n):
            r = lookup(n)[0]
            return (
                abs(
                    len(r["trial"]["crash_frames"]) - len(r["release"]["crash_frames"])
                ),
                abs(r["trial"]["best"] - r["release"]["best"]),
            )

        example = max(changed, key=difference)
        fresh, views = cameras(example)
        stamp = fresh["camera"]["first_different_request"]
        for tick in range(max(1, stamp - 8), min(stamp + 19, max(views[0].frames) + 1)):
            img, draw = canvas(
                "The first different move on a new road",
                f"Road {fresh['seed']}    /    Race clock {tick / 20:.2f} s",
            )
            for x, cam, r, label in zip(PANELS, views, ROLES, NAMES):
                text(draw, x, 149, label, 28, INK, True)
                img.paste(cam.at(tick, 365), (x, 203))
                text(
                    draw,
                    x,
                    593,
                    f"{fresh[r]['best']} points   /   {len(fresh[r]['crash_frames'])} crashes",
                    27,
                    INK,
                    True,
                )
            yield img, 14 if tick == stamp else 2
    img, draw = canvas(
        "Eight new practice roads",
        "Best score in one life / crashes during two minutes",
    )
    for x, h in ((49, "Road"), (440, NAMES[0]), (820, NAMES[1])):
        text(draw, x, 162, h, 23, MUTED, True)
    for i, n in enumerate(courses["unseen"]):
        item, _ = lookup(n)
        y = 215 + i * 47
        label = str(item["seed"]) + ("" if item["eligible"] else " (incomplete)")
        text(draw, 49, y, label, 25, INK)
        for x, r in zip((440, 820), ROLES):
            text(
                draw,
                x,
                y,
                f"{item[r]['best']}  /  {len(item[r]['crash_frames'])}",
                26,
                INK,
                True,
            )
    text(
        draw,
        49,
        648,
        f"{len(changed)} roads with different steering. {len(verdict['fresh_improved'])} improved.",
        25,
        GREEN,
        True,
    )
    yield img, 65


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        encode(args.output, shots(args.archives.resolve(), Path(tmp)))
