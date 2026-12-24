"""Show three recorded races and the eight previously unseen courses."""

from argparse import ArgumentParser
from contextlib import contextmanager, ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import ImageDraw

from refill_results import HERE, LAST, read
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


def row_and_entry(study, name):
    data = read(study / "measurements.json")
    group = data["qualification"]["chosen"][name]
    return data["attempts"][group][name], read(study / "archives.json")[group][name]


@contextmanager
def cameras(study, archives, name):
    row, entry = row_and_entry(study, name)
    with TemporaryDirectory() as tmp:
        dest = Path(tmp) / name
        unpack_archive(entry, archives / entry["asset"], dest)
        yield row, {r: Camera(dest / (name + "-" + r)) for r in ("release", "trial")}


def points(result):
    crashes = len(result["crash_frames"])
    return f"{result['total']} points    /    {crashes} crash" + (
        "" if crashes == 1 else "es"
    )


def picture(frame, d, x, label, cam, t, score, path=None):
    text(d, x, 152, label, 28, INK, True)
    img = cam.at(t, 358).copy()
    if path is not None:
        # The points lie on the original 256-pixel crop, in the scrolling road's coordinates.
        pts = [
            (round(a * img.width / 256), round(b * img.height / 256)) for a, b in path
        ]
        overlay = ImageDraw.Draw(img)
        overlay.line(pts, fill="#183e3d", width=5)
        overlay.line(pts, fill="#fbffec", width=2)
        a, b = pts[-1]
        overlay.rectangle((a - 11, b - 11, a + 11, b + 11), outline="#183e3d", width=3)
    frame.paste(img, (x, 204))
    text(d, x, 590, score, 29, INK, True)


def shots(current, previous):
    geometry = read(HERE / "geometry.json")
    with cameras(HERE, current, "corner2") as (row, cams):
        g = geometry["corner2"]
        t0 = g["frame"]
        assert (
            row["first_turn"]["frame"] == t0
            and cams["trial"].frames[t0] == g["picture"]
        )
        (route,) = [p for p in g["paths"] if p["clear"] and p["refill"]]
        assert route["offset"] == 8
        for t in range(t0 - 9, t0 + 26):
            frame, d = canvas(
                "The refill is eight steps to the right",
                f"Race clock {t / 20:.2f} s    /    Same road, same starting picture",
            )
            for x, role, label in zip(
                PANELS, ("release", "trial"), ("Selected driver", "Refill-aware driver")
            ):
                moves = row["first_turn"]["accepted"][role]
                labels = [
                    "+".join(k.removeprefix("Arrow") for k in tick) or "Coast"
                    for tick in moves
                ]
                picture(
                    frame,
                    d,
                    x,
                    label,
                    cams[role],
                    t,
                    "   ".join(labels),
                    route["points"] if t == t0 and role == "trial" else None,
                )
            text(
                d,
                44,
                653,
                "The marked path shows where the car can meet the refill as the road scrolls.",
                23,
                MUTED,
            )
            yield frame, 32 if t == t0 else 2
        crash = row["release"]["crash_frames"][0]
        for t in range(crash - 12, crash + 15):
            frame, d = canvas(
                "The first crash on that road",
                f"Race clock {t / 20:.2f} s    /    Final points across all lives below",
            )
            for x, role, label in zip(
                PANELS, ("release", "trial"), ("Selected driver", "Refill-aware driver")
            ):
                picture(frame, d, x, label, cams[role], t, points(row[role]))
            yield frame, 22 if t == crash else 1
    for idx, name in enumerate(("width06", "extraTick3"), 1):
        with ExitStack() as stack:
            old, old_cams = stack.enter_context(cameras(LAST, previous, name))
            new, new_cams = stack.enter_context(cameras(HERE, current, name))
            assert not any(p["refill"] for p in geometry[name]["paths"])
            crash = old["trial"]["crash_frames"][0]
            for t in range(crash - 13, crash + 13):
                frame, d = canvas(
                    f"Where the previous change lost points ({idx} of 2)",
                    f"Road {new['seed']}    /    Race clock {t / 20:.2f} s    /    Final points across all lives below",
                )
                for x, label, cam, result in zip(
                    PANELS,
                    ("Previous experimental driver", "Refill-aware driver"),
                    (old_cams["trial"], new_cams["trial"]),
                    (old["trial"], new["trial"]),
                ):
                    picture(frame, d, x, label, cam, t, points(result))
                text(
                    d,
                    44,
                    654,
                    "At the earlier steering decision, neither straight sideways path reached a refill.",
                    23,
                    MUTED,
                )
                yield frame, 24 if t == crash else 1
    courses = read(HERE / "courses.json")["unseen"]
    frame, d = canvas(
        "What happened on eight new roads?",
        "Two minutes per driver    /    Total points with crashes in parentheses",
    )
    for x, title in zip(
        (55, 320, 645, 1000),
        ("Road", "Selected driver", "Refill-aware driver", "Different moves"),
    ):
        text(d, x, 150, title, 23, MUTED, True)
    for i, (name, seed) in enumerate(courses.items()):
        row, _ = row_and_entry(HERE, name)
        y = 200 + i * 51
        text(d, 55, y, str(seed), 25, INK)
        for x, role in ((320, "release"), (645, "trial")):
            result = row[role]
            text(
                d,
                x,
                y,
                f"{result['total']}  ({len(result['crash_frames'])})"
                if row["eligible"]
                else "Incomplete clock",
                25,
                INK,
            )
        text(
            d,
            1000,
            y,
            str(row["camera"]["differing_requests"]) if row["eligible"] else "—",
            25,
            GREEN,
            True,
        )
    qualified = read(HERE / "measurements.json")["qualification"]
    text(
        d,
        55,
        653,
        f"{len(qualified['fresh_improved'])} of 8 new roads improved on changed steering.",
        26,
        GREEN,
        True,
    )
    yield frame, 68


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("current_archives", "previous_archives", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    encode(
        args.output,
        shots(args.current_archives.resolve(), args.previous_archives.resolve()),
    )
