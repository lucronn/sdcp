"""Show the measured obstacle pixels, their original road and the largest other native score change."""

import subprocess
import sys
from argparse import ArgumentParser
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

from edge_probe import HERE, filtered, load_trial, read

sys.path.insert(0, str(HERE.parent / "hold-the-racing-escape"))
from escape_film import Camera, FPS, GREEN, INK, MUTED, PAPER, pair, text


def pixel_page(cameras, baseline, trial):
    measured = read(HERE / "edge-probes.json")
    tick = 260
    photos = []
    masks = []
    for cam in cameras:
        raw = (cam.folder / "pictures" / (cam.frames[tick] + ".jpg")).read_bytes()
        board = baseline.track_image(raw)
        colors = baseline.race_colors(board)
        photos.append(board)
        masks.append(baseline.confirmed_road_edges(colors.hazards, colors.mixed))
    difference = ImageChops.difference(*masks)
    count = difference.width * difference.height - difference.histogram()[0]
    assert (
        count
        == measured["decisions"][str(tick)]["maps"]["obstacles"][
            "original_different_pixels"
        ]
    )
    cleaned = [filtered(trial, m) for m in masks]
    assert not ImageChops.difference(*cleaned).getbbox()
    left, top, right, bottom = difference.getbbox()
    side = max(right - left, bottom - top) + 14
    cx, cy = (left + right) // 2, (top + bottom) // 2
    box = (cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side)
    canvas = Image.new("RGB", (960, 600), PAPER)
    d = ImageDraw.Draw(canvas)
    text(d, 35, 28, "Thirteen orange pixels changed the turn", 37, INK, True)
    text(
        d,
        36,
        84,
        "Road 601194 at 13.00 seconds. Orange shows pixels the planner counts as obstacles.",
        20,
        MUTED,
    )
    for x, photo, mask, label in zip(
        (40, 353, 665),
        (*photos, photos[1]),
        (*masks, cleaned[1]),
        ("First camera", "Second camera", "Both after filtering"),
        strict=True,
    ):
        cut = mask.crop(box)
        backdrop = ImageOps.grayscale(photo.crop(box)).convert("RGB")
        backdrop = Image.blend(
            backdrop, Image.new("RGB", backdrop.size, "#f2eee0"), 0.73
        )
        backdrop.paste("#bd4707", mask=cut)
        canvas.paste(backdrop.resize((245, 245), Image.Resampling.NEAREST), (x, 179))
        d.rectangle((x, 179, x + 244, 423), outline="#b4b2a4", width=1)
        text(d, x, 137, label, 24, GREEN, True)
        n = cut.width * cut.height - cut.histogram()[0]
        text(d, x, 454, f"{n} obstacle pixels", 23, INK, True)
    text(
        d,
        36,
        534,
        "The new rule keeps a pixel if it belongs to a solid three-by-three square.",
        22,
        INK,
    )
    return canvas, box


def result_frame(cam, result):
    peak = read(cam.folder / "practice.json")["racing_peak_picture"]
    if peak["score"] == result["best"]:
        return peak["frame"]
    return result["crash_frames"][result["cards"].index(result["best"])]


def film(root, baseline, candidate, kit, out):
    sys.path[:0] = [str(baseline), str(kit)]
    import agent

    trial = load_trial(candidate)
    prior = [Camera(root / s / "held8/held8-trial") for s in ("reference", "live")]
    pixel, box = pixel_page(prior, agent, trial)
    stats = read(HERE / "native.json")
    timing = read(HERE / "replay.json")["timing"]
    assert stats["complete"]
    rows = stats["roads"]

    def change(road):
        row = rows[road]
        a = row["attempts"][row["selected"]]
        return a["trial"]["best"] - a["release"]["best"]

    [original_road] = [
        n
        for n, r in rows.items()
        if r["seed"] == read(HERE / "edge-probes.json")["road"]
    ]
    other = max((n for n in rows if n != original_road), key=lambda n: abs(change(n)))
    examples = []
    for name in (original_road, other):
        row = rows[name]
        cams = [
            Camera(root / row["selected"] / name / (name + "-" + r))
            for r in ("release", "trial")
        ]
        results = [
            row["attempts"][row["selected"]][key] for key in ("release", "trial")
        ]
        examples.append((row, cams, results, change(name)))
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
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
        for i in range(36 * FPS):
            t = i / FPS
            canvas = Image.new("RGB", (960, 600), PAPER)
            d = ImageDraw.Draw(canvas)
            if t < 6:
                text(d, 35, 26, "Same road. Same car. Left or up?", 38, INK, True)
                text(
                    d,
                    36,
                    80,
                    "The same notebook replayed two native cameras. Its first different choice came at 13.00 s.",
                    19,
                    MUTED,
                )
                tick = min(260, 238 + int(t * 6))
                pair(
                    canvas,
                    d,
                    prior,
                    [tick, tick],
                    ("First recording", "Second recording"),
                    [None, None],
                    ["First move at 13.00 s     Left", "First move at 13.00 s     Up"],
                )
                if tick == 260:
                    for x in (38, 506):
                        l, u, r, b = [int(v * 280 / 256) for v in box]
                        d.rectangle(
                            (x + l, 158 + u, x + r, 158 + b), outline="#a14421", width=2
                        )
                text(
                    d,
                    36,
                    551,
                    "The car location, health and estimated road speed agreed.",
                    20,
                    INK,
                )
            elif t < 13:
                canvas = pixel
            elif t < 29:
                j = int((t - 13) // 8)
                elapsed = (t - 13) % 8
                row, cams, results, gain = examples[j]
                text(
                    d,
                    35,
                    26,
                    f"Road {row['seed']}    {gain:+d} points with the filter",
                    36,
                    INK,
                    True,
                )
                text(
                    d,
                    36,
                    80,
                    "Both notebooks drive their own live race. The score shown is the best life in two minutes.",
                    19,
                    MUTED,
                )
                start = row["between_drivers"]["first_different_request"] or 4
                ticks = (
                    [
                        min(
                            max(c.frames),
                            max(min(c.frames), start - 4 + int(elapsed * 9)),
                        )
                        for c in cams
                    ]
                    if elapsed < 4
                    else [
                        result_frame(c, r) for c, r in zip(cams, results, strict=True)
                    ]
                )
                titles = (
                    ["First steering difference", "First steering difference"]
                    if elapsed < 4
                    else [
                        f"{r['best']} points    ·    {len(r['cards'])} "
                        + ("crash" if len(r["cards"]) == 1 else "crashes")
                        for r in results
                    ]
                )
                pair(
                    canvas,
                    d,
                    cams,
                    ticks,
                    ("Earlier notebook", "With the filter"),
                    [None, None],
                    titles,
                )
                text(
                    d,
                    36,
                    551,
                    "Same course and time allowance. Each camera has its own clock.",
                    20,
                    INK,
                )
            else:
                text(d, 35, 26, "What happened over eight roads", 38, INK, True)
                text(
                    d,
                    36,
                    80,
                    "Two minutes per driver on each course. Points add the best life from each race.",
                    19,
                    MUTED,
                )
                for x, s in zip(
                    (36, 470, 704),
                    ("Eight courses", "Earlier notebook", "With the filter"),
                    strict=True,
                ):
                    text(d, x, 162, s, 23, GREEN, True)
                for y, label, key in (
                    (224, "Combined best scores", "best"),
                    (278, "Crashes", "crashes"),
                ):
                    text(d, 36, y, label, 28, INK, True)
                    for x, k in zip((470, 704), ("release", "trial"), strict=True):
                        text(
                            d,
                            x,
                            y,
                            f"{stats['totals_on_complete'][k][key]:,}",
                            28,
                            INK,
                            True,
                        )
                text(
                    d,
                    36,
                    382,
                    f"Higher score on {len(stats['higher_than_two_tick'])} roads. Lower on {len(stats['lower_than_two_tick'])}.",
                    24,
                    INK,
                )
                before, after = [
                    timing[k]["median_step_cpu_ms"] for k in ("release", "trial")
                ]
                text(
                    d,
                    36,
                    435,
                    f"Median decision CPU on the Mac    {before:.3f} ms → {after:.3f} ms",
                    23,
                    INK,
                )
                text(
                    d,
                    36,
                    550,
                    "Game scores are read from the pictures. Timing uses the same archived pictures for both drivers.",
                    17,
                    MUTED,
                )
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Unable to encode the measured races")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("root", "baseline", "candidate", "kit", "output"):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    film(
        *(
            getattr(a, n).resolve()
            for n in ("root", "baseline", "candidate", "kit", "output")
        )
    )
