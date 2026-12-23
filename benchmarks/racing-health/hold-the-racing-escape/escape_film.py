"""Show the first and fifth escapes, followed by the same camera driver on two roads."""

from argparse import ArgumentParser
from pathlib import Path
import json
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera
from obstacle_film import INK, GREEN, MUTED, PAPER, text

FPS = 12
X = (38, 506)


def pair(canvas, draw, cams, ticks, labels, samples, captions):
    for x, cam, tick, label, sample, caption in zip(
        X, cams, ticks, labels, samples, captions, strict=True
    ):
        text(draw, x, 117, label, 24, GREEN, True)
        board = cam.at(tick, 280)
        canvas.paste(board, (x, 158))
        if sample and sample.get("car"):
            cx, cy = sample["car"]
            bx = max(0, min(216, cx - 20))
            by = max(0, min(216, cy - 20))
            crop = cam.at(tick, 256).crop((bx, by, bx + 40, by + 40))
            canvas.paste(
                crop.resize((110, 110), Image.Resampling.NEAREST), (x + 290, 158)
            )
            draw.rectangle((x + 290, 158, x + 399, 267), outline=MUTED, width=1)
            text(draw, x + 290, 281, "Car detail", 15, MUTED)
            draw.rectangle(
                (
                    x + bx * 280 // 256,
                    158 + by * 280 // 256,
                    x + (bx + 40) * 280 // 256,
                    158 + (by + 40) * 280 // 256,
                ),
                outline="#7c3146",
                width=2,
            )
        text(draw, x, 457, caption, 21, INK, True)
        text(draw, x, 492, f"Camera   {tick / 20:.2f} s", 17, MUTED)


def film(root, out):
    m = json.loads((HERE / "results.json").read_text())
    assert m["complete"]
    fresh = json.loads((HERE / "fresh.json").read_text())
    assert fresh["complete"]
    roads = fresh["roads"]
    changed = [
        name
        for name, r in roads.items()
        if r["comparison"]["first_different_request"] is not None
    ]
    featured = (
        max(
            changed,
            key=lambda n: abs(roads[n]["candidate_best"] - roads[n]["selected_best"]),
        )
        if changed
        else None
    )
    fresh_cams = []
    if featured:
        record = roads[featured]
        for role in ("selected", "camera"):
            fresh_cams.append(
                Camera(root / record["selected"][role] / (featured + "-player"))
            )
    summary_at = 48 if featured else 42

    def row(case):
        return m["attempts"][m["selected"][case]]

    cams = {}
    for case, folder in m["selected"].items():
        root_case = root / folder
        road = json.loads((root_case / "player-audit.json").read_text())["road"]
        cams[case] = Camera(root_case / (road + "-player"))
    cmd = [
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
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for i in range((summary_at + 7) * FPS):
            t = i / FPS
            frame = Image.new("RGB", (960, 600), PAPER)
            d = ImageDraw.Draw(frame)
            if t >= summary_at:
                heading = "Eight roads neither driver had practiced"
                sub = "Each driver had two minutes per road. The score is its best life on each road, added up."
                for x, label in zip(
                    (39, 510, 750), ("Across eight roads", "Selected", "Camera driver")
                ):
                    text(d, x, 180, label, 22, GREEN, True)
                for y, label, metric in (
                    (245, "Combined best scores", "best"),
                    (322, "Crashes", "crashes"),
                ):
                    total = fresh["totals"]
                    for x, value in zip(
                        (39, 510, 750),
                        (
                            label,
                            f"{total['selected_' + metric]:,}",
                            f"{total['candidate_' + metric]:,}",
                        ),
                    ):
                        text(d, x, y, value, 29, INK, True)
                equal = sum(
                    r["candidate_best"] == r["selected_best"] for r in roads.values()
                )
                text(
                    d,
                    39,
                    435,
                    f"Best score improved on {len(fresh['better'])}, tied on {equal} and fell on {len(fresh['lower'])}.",
                    24,
                    INK,
                )
                footer = (
                    f"{len(changed)} of eight roads had a different steering decision."
                )
            elif t >= 42:
                heading = "Where a fresh road changed"
                sub = f"Practice road {record['seed']}. Both cameras share the same game clock."
                tick = min(
                    2396,
                    max(
                        4,
                        record["comparison"]["first_different_request"]
                        - 4
                        + int((t - 42) * 7),
                    ),
                )
                captions = [
                    f"Best {record[k + '_best']}   ·   {record[k + '_crashes']} crashes"
                    for k in ("selected", "candidate")
                ]
                pair(
                    frame,
                    d,
                    fresh_cams,
                    [tick, tick],
                    ("Selected driver", "Camera driver"),
                    [None, None],
                    captions,
                )
                footer = "Both drivers chose their own moves for the full two minutes."
            elif t < 24:
                life = "first" if t < 12 else "fifth"
                sec = t % 12
                probe = m["probes"][life]
                cameras = [cams[side + "-" + life] for side in ("left", "up")]
                labels = ("Turn back toward the stripe", "Hold the escape")
                if sec < 8:
                    tick = probe["first_possible_picture"] - 9 + int(sec * 4.6)
                    samples = [
                        probe["windows"][side][str(tick)] for side in ("left", "up")
                    ]
                    captions = [
                        f"Gauge   {s['filled_rows']} / 16"
                        if s.get("clear")
                        else "Gauge obscured"
                        for s in samples
                    ]
                    heading = f"One more decision on the {life} life"
                    sub = "Both cars begin by turning left. Their next moves last 0.20 seconds."
                    footer = "The left car turns right again. The right car moves up while the obstacle scrolls down."
                    pair(frame, d, cameras, [tick] * 2, labels, samples, captions)
                else:
                    ends = [probe[side] for side in ("left", "up")]
                    ticks = [
                        e["frame"] if e["crashed"] else max(c.frames)
                        for e, c in zip(ends, cameras, strict=True)
                    ]
                    heading = f"Where the {life} life ended"
                    sub = "Each camera stops at its own crash card or at the two-minute limit."
                    captions = [
                        f"{e['score']} points  ·  "
                        + ("crash" if e["crashed"] else "finish")
                        for e in ends
                    ]
                    footer = "After the second decision, the ordinary driver chose every remaining move."
                    pair(frame, d, cameras, ticks, labels, [None, None], captions)
            else:
                domain = "target" if t < 33 else "clean"
                sec = (t - 24) % 9
                r = m["camera"][domain]
                cases = ["selected-" + domain, "camera-" + domain]
                cameras = [cams[k] for k in cases]
                seed = 507116 if domain == "target" else 160215
                heading = (
                    "Can the driver find the turn for itself?"
                    if domain == "target"
                    else "Can it keep a clean road clean?"
                )
                sub = f"Road {seed}. The same experimental notebook drives both courses from the game pictures."
                start = r["interventions"][0]["frame"]
                tick = start - 4 + int(sec * 4.5)
                if sec < 6:
                    samples = [
                        r["windows"][key][str(tick)] for key in ("selected", "camera")
                    ]
                    ticks = [tick] * 2
                else:
                    samples = [None, None]
                    ticks = [max(c.frames) for c in cameras]
                captions = [
                    f"Best {row(case)['best']}   ·   {len(row(case)['cards'])} crashes"
                    for case in cases
                ]
                footer = f"The camera driver changed {len(r['interventions'])} of its own 599 replies on this road."
                pair(
                    frame,
                    d,
                    cameras,
                    ticks,
                    ("Selected driver", "Camera driver"),
                    samples,
                    captions,
                )
            text(d, 38, 24, heading, 38, INK, True)
            text(d, 39, 77, sub, 19, MUTED)
            text(d, 39, 552, footer, 18, INK)
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Unable to encode the comparison")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("recordings", type=Path)
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    film(a.recordings, a.output)
