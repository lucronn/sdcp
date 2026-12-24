"""Show a measured six-pixel steering decision and the frozen drivers on the eight-road panel."""

from argparse import ArgumentParser
from hashlib import sha256
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "stable-racing-edges"
sys.path.insert(0, str(PREVIOUS))
from edge_film import (
    Camera,
    FPS,
    GREEN,
    INK,
    MUTED,
    PAPER,
    pair,
    read,
    result_frame,
    text,
)


def first_key(action):
    if action[0] == "skip":
        return "wait"
    if action[0] == "press_key":
        return action[1]["key"]
    [first, *_] = action[1]["steps"]
    return " + ".join(k.removeprefix("Arrow").lower() for k in first["keys"]) or "wait"


def cameras(root, name, row):
    return [
        Camera(root / row["selected"] / name / (name + "-" + role))
        for role in ("release", "trial")
    ]


def patch_page(cam, probe, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    frame = probe["frame"]
    left, right = probe["cameras"].values()
    assert left["picture"] == right["picture"] == cam.frames[frame]
    parts = left["maps"][0]["removed_components"]
    matching = [
        p
        for p in parts
        if p.get("remove_alone") == "both" and p.get("restore_alone") == "none"
    ]
    [part] = matching
    assert part in right["maps"][0]["removed_components"]
    pixels = part["tested_pixels"]
    assert len(pixels) == part["pixels"]
    image_key = cam.frames[frame]
    raw = (cam.folder / "pictures" / (image_key + ".jpg")).read_bytes()
    assert sha256(raw).hexdigest() == image_key
    board = agent.track_image(raw)
    n = len(pixels)
    surface = Image.new("RGB", (960, 600), PAPER)
    d = ImageDraw.Draw(surface)
    text(d, 35, 25, f"{n} blue pixels changed the next move", 37, INK, True)
    text(
        d,
        36,
        81,
        "Road 242189 at 22.40 seconds. Both drivers received this picture.",
        21,
        MUTED,
    )
    x, y, r, b = part["box"]
    cx, cy = (x + r) // 2, (y + b) // 2
    box = (cx - 7, cy - 7, cx + 8, cy + 8)
    overview = board.convert("RGB").resize((300, 300), Image.Resampling.NEAREST)
    ov = ImageDraw.Draw(overview)
    ov.rectangle(tuple(round(v * 300 / 256) for v in box), outline="#95263e", width=2)
    surface.paste(overview, (36, 167))
    cut = board.crop(box).convert("RGB")
    surface.paste(cut.resize((198, 198), Image.Resampling.NEAREST), (376, 196))
    selected = Image.new("RGB", cut.size, "#eeeade")
    for px, py in pixels:
        selected.putpixel((px - box[0], py - box[1]), (38, 84, 176))
    surface.paste(selected.resize((198, 198), Image.Resampling.NEAREST), (663, 196))
    for lx, label in [(36, "Camera"), (376, "Magnified"), (663, "Pixels tested")]:
        text(d, lx, 131, label, 23, GREEN, True)
    before, after = [first_key(left["actions"][kind]) for kind in ("none", "both")]
    text(
        d,
        36,
        503,
        f"Keep those pixels     {before.title()}          Remove just those pixels     {after.title()}",
        25,
        INK,
        True,
    )
    text(
        d,
        36,
        552,
        "Restoring the same pixels also restored the original move on both recordings.",
        20,
        MUTED,
    )
    return surface


def crash_page(panel, followup):
    earlier = read(PREVIOUS / "split-results.json")
    base = read(PREVIOUS / "native.json")["roads"]
    cases = (
        ("No filter", "control"),
        ("Obstacles only", "obstacles"),
        ("Refills only", "refills"),
        ("Both filters", "both"),
    )

    def chosen(row, role):
        return row["attempts"][row["selected"]][role] if row["complete"] else None

    first = {
        "control": chosen(base["held1"], "release"),
        "both": chosen(base["held1"], "trial"),
        **{k: chosen(v, "trial") for k, v in earlier.items()},
    }
    second = {
        "control": chosen(panel["roads"]["held7"], "release"),
        "both": chosen(base["held7"], "trial"),
        "refills": chosen(panel["roads"]["held7"], "trial"),
        "obstacles": chosen(followup["obstacle_only"], "trial"),
    }
    surface = Image.new("RGB", (960, 600), PAPER)
    d = ImageDraw.Draw(surface)
    text(d, 35, 25, "Same filter, different road", 38, INK, True)
    text(d, 36, 82, "Each entry shows the first life in a two-minute race.", 21, MUTED)
    for x, label in ((36, "Filter"), (354, "Road 242189"), (656, "Road 820648")):
        text(d, x, 150, label, 23, GREEN, True)
    for j, (name, key) in enumerate(cases):
        y = 208 + 69 * j
        text(d, 36, y, name, 25, INK, True)
        for x, v in ((354, first[key]), (656, second[key])):
            caption = (
                "Incomplete"
                if v is None
                else (
                    f"{v['cards'][0]} at crash"
                    if v["cards"]
                    else f"{v['final']} at finish"
                )
            )
            text(d, x, y, caption, 24, INK)
    timeline = followup["combined_vs_refill_steering"]
    first_crash = second["refills"]["crash_frames"][0]
    assert first_crash == second["both"]["crash_frames"][0]
    assert all(
        timeline[k] is None or timeline[k] > first_crash
        for k in ("first_different_request", "first_different_picture")
    )
    text(
        d,
        36,
        548,
        f"Refills alone repeated every picture and move through the {first_crash / 20:.1f}-second crash.",
        20,
        MUTED,
    )
    return surface


def film(root, player, kit, out, *, compare_crashes=False):
    panel = read(HERE / "results.json")
    extra = (
        crash_page(panel, read(HERE / "crash-comparison.json"))
        if compare_crashes
        else None
    )
    traces = read(HERE / "first-turns.json")
    rows = panel["roads"]
    one = rows["held1"]
    old = cameras(root, "held1", one)
    page = patch_page(old[0], traces["held1"], player, kit)
    complete = {n: r for n, r in rows.items() if r["complete"]}

    def scores(row):
        p = row["attempts"][row["selected"]]
        return p["release"], p["trial"]

    def delta(n):
        a, b = scores(complete[n])
        return b["best"] - a["best"]

    other = max(
        (n for n in complete if n != "held1"),
        key=lambda n: abs(delta(n)),
        default="held1",
    )
    featured = complete[other]
    others = cameras(root, other, featured)
    last = rows["held8"]
    original = read(PREVIOUS / "edge-probes.json")
    assert original["road"] == last["seed"] == 601194
    previous_driver = PREVIOUS.parent / "shorter-sideways-driver"
    ref = read(previous_driver / "results.json")["roads"]["held8"]
    earlier = read(previous_driver / "expected-paths.json")["held8"]["expected_best"]
    later = ref["attempts"][ref["selected"]]["trial"]["best"]
    assert ref["predicted_path"]["score_matched"] and earlier == later == 672
    comparison_values = [
        ("Two earlier drives", f"{earlier}   /   {later}"),
        ("Filter obstacles and refills", str(last["combined_filter"]["best"])),
        (
            "New unfiltered control",
            str(scores(last)[0]["best"]) if last["complete"] else "Incomplete",
        ),
        (
            "Filter refills only",
            str(scores(last)[1]["best"]) if last["complete"] else "Incomplete",
        ),
    ]
    args = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "960x600",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for i in range((46 if compare_crashes else 40) * FPS):
            t = i / FPS
            canvas = Image.new("RGB", (960, 600), PAPER)
            d = ImageDraw.Draw(canvas)
            if t < 7:
                tick = traces["held1"]["frame"]
                display = min(tick + 36, tick - 12 + int(t * 8))
                modes = traces["held1"]["cameras"]
                text(d, 35, 25, "The same road, one different key", 38, INK, True)
                text(
                    d,
                    36,
                    81,
                    "The car scores by staying on the stripe. Blue marks can refill its health.",
                    20,
                    MUTED,
                )
                caps = [
                    f"At {tick / 20:.2f} s     "
                    + first_key(
                        modes[role]["actions"][modes[role]["recorded_mode"]]
                    ).title()
                    for role in ("release", "trial")
                ]
                pair(
                    canvas,
                    d,
                    old,
                    [display, display],
                    ("Earlier driver", "Refill filter"),
                    [None, None],
                    caps,
                )
                text(
                    d,
                    36,
                    551,
                    "Road 242189. Two independent two-minute drives from the game camera.",
                    20,
                    MUTED,
                )
            elif t < 14:
                canvas = page
            elif t < 24:
                a, b = scores(featured)
                start = featured["between_drivers"]["first_different_request"] or 4
                text(
                    d,
                    35,
                    25,
                    f"Road {featured['seed']}    {delta(other):+d} points",
                    37,
                    INK,
                    True,
                )
                text(
                    d,
                    36,
                    81,
                    "Largest score change among the seven follow-up roads with complete clocks.",
                    19,
                    MUTED,
                )
                if t < 19:
                    ticks = [
                        min(
                            max(c.frames),
                            max(min(c.frames), start - 6 + int((t - 14) * 9)),
                        )
                        for c in others
                    ]
                    caps = [
                        "First steering difference"
                        if featured["between_drivers"]["first_different_request"]
                        else "Same steering"
                    ] * 2
                else:
                    ticks = [
                        result_frame(c, v) for c, v in zip(others, (a, b), strict=True)
                    ]
                    caps = [
                        f"{v['best']} points    ·    {len(v['cards'])} "
                        + ("crash" if len(v["cards"]) == 1 else "crashes")
                        for v in (a, b)
                    ]
                pair(
                    canvas,
                    d,
                    others,
                    ticks,
                    ("Earlier driver", "Refill filter"),
                    [None, None],
                    caps,
                )
                text(
                    d,
                    36,
                    551,
                    "Each car chooses every move. Scores come from the game pictures.",
                    20,
                    MUTED,
                )
            elif t < 31:
                text(d, 35, 25, "The road that scored 672 twice", 38, INK, True)
                text(
                    d,
                    36,
                    81,
                    "Road 601194. Best life during each two-minute drive.",
                    21,
                    MUTED,
                )
                for j, (label, val) in enumerate(comparison_values):
                    y = 160 + j * 78
                    text(d, 36, y, label, 26, INK)
                    text(d, 580, y, val, 30, GREEN, True)
                text(
                    d,
                    36,
                    550,
                    (
                        f"The first steering change came at {last['between_drivers']['first_different_request'] / 20:.2f} s. The original refill disagreement came at 23.80 s."
                        if last["complete"]
                        and last["between_drivers"]["first_different_request"]
                        is not None
                        else "All scores are read from the pictures at the same two-minute limit."
                    ),
                    19,
                    MUTED,
                )
            elif extra is not None and t < 37:
                canvas = extra
            else:
                text(d, 35, 25, "Eight roads with the refill filter", 38, INK, True)
                text(
                    d,
                    36,
                    79,
                    "Best life on each road. Every score comes from a native race.",
                    20,
                    MUTED,
                )
                for x, label in (
                    (36, "Road"),
                    (267, "Earlier"),
                    (468, "Refill filter"),
                    (727, "Difference"),
                ):
                    text(d, x, 128, label, 22, GREEN, True)
                for j, (n, r) in enumerate(rows.items()):
                    y = 172 + j * 40
                    vals = (
                        (
                            r["seed"],
                            scores(r)[0]["best"],
                            scores(r)[1]["best"],
                            f"{delta(n):+d}",
                        )
                        if r["complete"]
                        else (r["seed"], "Incomplete", "Incomplete", "—")
                    )
                    for x, v in zip((36, 267, 468, 727), vals, strict=True):
                        text(d, x, y, str(v), 23, INK)
                x, y = (panel["totals_on_complete"][k] for k in ("release", "trial"))
                text(
                    d,
                    36,
                    519,
                    f"Total   {x['best']:,} → {y['best']:,}        Crashes   {x['crashes']} → {y['crashes']}",
                    26,
                    INK,
                    True,
                )
                text(
                    d,
                    36,
                    563,
                    f"{len(complete)} complete pairs. The 242189 pair comes from the earlier published race.",
                    17,
                    MUTED,
                )
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("recordings", "player", "kit", "output"):
        p.add_argument(n, type=Path)
    p.add_argument("--compare-crashes", action="store_true")
    a = p.parse_args()
    film(
        a.recordings.resolve(),
        a.player.resolve(),
        a.kit.resolve(),
        a.output.resolve(),
        compare_crashes=a.compare_crashes,
    )
