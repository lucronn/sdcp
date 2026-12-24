"""Show the observed health, accepted keys, first crash and every newly drawn road."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image

from range_results import HERE, read
from corner_replay import (
    Camera,
    PANELS,
    GREEN,
    INK,
    MUTED,
    canvas,
    encode,
    text,
    unpack_archive,
)

ROLES = ("release", "trial")
LABELS = ("Selected driver", "One extra tick")


def keys(accepted):
    return "   ".join(
        "+".join(x.removeprefix("Arrow") for x in k) if k else "Coast" for k in accepted
    )


def counts(n):
    return "1 crash" if n == 1 else f"{n} crashes"


def shots(archives, tmp):
    data = read(HERE / "measurements.json")
    q = data["qualification"]
    manifests = read(HERE / "archives.json")
    fresh = list(read(HERE / "courses.json")["unseen"])

    def row(n):
        return data["attempts"][q["chosen"][n]][n]

    def cameras(n):
        folder = tmp / n
        e = manifests[q["chosen"][n]][n]
        unpack_archive(e, archives / e["asset"], folder)
        return [Camera(folder / (n + "-" + r)) for r in ROLES]

    tgt = row("corner2")
    cams = cameras("corner2")
    f = tgt["first_turn"]
    if not tgt["eligible"] or not f:
        raise ValueError("The two target races lack a comparable steering change")
    stamp = f["frame"]
    observed = next(i for i in f["crossed"]["release_trial"]["readings"] if i["binary"])
    values = (observed["binary"], observed["fractional"])
    budgets = (
        f["planner_costs"]["values"]["detour_ticks"] if f["planner_costs"] else None
    )
    for t in range(stamp - 16, stamp + 20):
        img, d = canvas(
            "Can one extra tick get the car through?",
            f"Game clock {t / 20:.2f} s    /    Same practice road    /    Slow motion",
        )
        for idx, (x, cam, r, label) in enumerate(zip(PANELS, cams, ROLES, LABELS)):
            text(d, x, 150, label, 29, INK, True)
            img.paste(cam.at(t, 358), (x, 200))
            if t == stamp:
                cx, cy, health = values[idx]
                enlarged = (
                    cam.at(t, 256)
                    .crop((cx - 13, cy - 13, cx + 13, cy + 13))
                    .resize((136, 136), Image.Resampling.NEAREST)
                )
                img.paste(enlarged, (x + 377, 201))
                text(d, x + 377, 351, f"{health:.1%}", 29, GREEN, True)
                text(d, x + 377, 391, "meter reading", 19, MUTED)
                if budgets:
                    allowed = (
                        budgets[0]
                        if idx == 0
                        else budgets[0] + int(budgets[1] > budgets[0])
                    )
                    text(d, x + 377, 442, f"{50 * allowed} ms", 27, GREEN, True)
                    text(d, x + 377, 483, "allowed off stripe", 17, MUTED)
            text(d, x, 588, keys(f["accepted"][r]), 26, GREEN if idx else INK, True)
        text(
            d,
            44,
            649,
            f"The driver chose these keys at {stamp / 20:.2f} seconds. Each lasts 50 ms.",
            23,
            MUTED,
        )
        yield img, 26 if t == stamp else 2
    impact = tgt["release"]["crash_frames"][0]
    for t in range(impact - 15, impact + 15):
        img, d = canvas(
            "The first crash on the original road",
            f"Game clock {t / 20:.2f} s    /    Both drivers are making their own decisions",
        )
        for x, cam, r, label in zip(PANELS, cams, ROLES, LABELS):
            text(d, x, 148, label, 29, INK, True)
            img.paste(cam.at(t, 364), (x, 201))
            text(
                d,
                x,
                596,
                counts(sum(c <= t for c in tgt[r]["crash_frames"])),
                29,
                GREEN if r == "trial" else INK,
                True,
            )
        yield img, 22 if t == impact else 2
    for t in range(4, 2397, 24):
        img, d = canvas(
            "Two minutes on the same road",
            f"Game clock {t / 20:.2f} s    /    Original game frames at 12× speed",
        )
        for x, cam, r, label in zip(PANELS, cams, ROLES, LABELS):
            text(d, x, 148, label, 29, INK, True)
            img.paste(cam.at(t, 364), (x, 201))
            text(
                d,
                x,
                598,
                counts(sum(c <= t for c in tgt[r]["crash_frames"])),
                28,
                GREEN if r == "trial" else INK,
                True,
            )
        yield img, 1
    img, d = canvas(
        "At the finish",
        "Total points across all lives    /    Two-minute Ubuntu practice races",
    )
    for x, cam, r, label in zip(PANELS, cams, ROLES, LABELS):
        v = tgt[r]
        text(d, x, 148, label, 29, INK, True)
        img.paste(cam.at(max(cam.frames), 360), (x, 201))
        text(
            d,
            x,
            584,
            f"{v['total']} points    /    {counts(len(v['crash_frames']))}",
            30,
            GREEN if r == "trial" else INK,
            True,
        )
        text(d, x, 648, f"Best life    {v['best']}", 22, MUTED)
    yield img, 48
    reference = row("width06")
    hits = reference["trial"]["crash_frames"]
    if hits and not reference["release"]["crash_frames"]:
        pair = cameras("width06")
        stamp = hits[0]
        for t in range(stamp - 8, stamp + 11):
            img, d = canvas(
                "The same change cost a clean finish",
                f"Reference road {reference['seed']}    /    Game clock {t / 20:.2f} s",
            )
            for x, cam, r, label in zip(PANELS, pair, ROLES, LABELS):
                result = reference[r]
                text(d, x, 148, label, 29, INK, True)
                img.paste(cam.at(t, 364), (x, 201))
                text(
                    d,
                    x,
                    588,
                    f"{result['total']} points    /    {counts(len(result['crash_frames']))}",
                    28,
                    INK,
                    True,
                )
            text(d, 44, 650, "Final scores over two minutes", 23, MUTED)
            yield img, 20 if t == stamp else 2
    shown = [n for n in fresh if row(n)["eligible"] and row(n)["first_turn"]]
    if shown:
        chosen = max(shown, key=lambda n: abs(q["deltas"][n]["total"]))
        v = row(chosen)
        pair = cameras(chosen)
        event = v["first_turn"]
        tick = event["frame"]
        for t in range(tick - 10, tick + 16):
            img, d = canvas(
                "The first different move on a new road",
                f"Road {v['seed']}    /    Race clock {t / 20:.2f} s",
            )
            for x, cam, r, label in zip(PANELS, pair, ROLES, LABELS):
                text(d, x, 148, label, 29, INK, True)
                img.paste(cam.at(t, 361), (x, 201))
                text(
                    d,
                    x,
                    588,
                    keys(event["accepted"][r]),
                    25,
                    GREEN if r == "trial" else INK,
                    True,
                )
            text(
                d,
                44,
                657,
                f"Two-minute scores    {v['release']['total']} and {v['trial']['total']}",
                22,
                MUTED,
            )
            yield img, 20 if t == tick else 2
    for start in (0, 8):
        img, d = canvas(
            "Sixteen new practice roads",
            f"Roads {start + 1}–{start + 8}    /    Total points across all lives    /    Crashes in parentheses",
        )
        for x, s in (
            (55, "Road"),
            (335, "Selected driver"),
            (684, "One extra tick"),
            (1005, "Different moves"),
        ):
            text(d, x, 152, s, 22, MUTED, True)
        for i, n in enumerate(fresh[start : start + 8]):
            v = row(n)
            y = 199 + i * 54
            text(d, 55, y, str(v["seed"]), 25, INK)
            for x, r in ((335, "release"), (684, "trial")):
                text(
                    d,
                    x,
                    y,
                    f"{v[r]['total']}  ({len(v[r]['crash_frames'])})",
                    25,
                    INK,
                    r == "trial",
                )
            text(d, 1005, y, str(v["camera"]["differing_requests"]), 25, GREEN, True)
        yield img, 48


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path)
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    with TemporaryDirectory() as tmp:
        encode(a.output, shots(a.archives.resolve(), Path(tmp)))
