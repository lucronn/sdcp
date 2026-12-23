"""Show the registered reference, independent live games and the complete comparison."""

import json, sys, subprocess
from argparse import ArgumentParser
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hold-the-racing-escape"))
from escape_film import Camera, FPS, GREEN, INK, MUTED, PAPER, pair, text

sys.path.insert(0, str(HERE.parent / "sideways-before-up"))
from sideways_film import camera_detail


def read(p):
    return json.loads(p.read_bytes())


def film(root, probes, out, player):
    sys.path.insert(0, str(player))
    import agent

    r = read(HERE / "results.json")
    assert r["complete"]
    roads = r["roads"]
    expected = read(HERE / "expected-paths.json")
    historical = read(HERE.parent / "sideways-before-up/results.json")
    short = read(HERE.parent / "shorter-sideways-turns/results.json")
    name = "held2"
    timing = short["selected"][short["portable_cap"] + "-" + name]
    a, b = (
        Camera(probes / timing / (name + "-player")),
        Camera(root / roads[name]["selected"] / name / (name + "-trial")),
    )
    rescue = "held6"
    row = roads[rescue]
    previous, new = [
        Camera(root / row["selected"] / rescue / (rescue + "-" + role))
        for role in ("release", "trial")
    ]
    old, trial = [
        row["attempts"][row["selected"]][role] for role in ("release", "trial")
    ]
    match = [
        n
        for n, v in roads.items()
        if v.get("predicted_path")
        and all(
            v["predicted_path"][k]
            for k in (
                "program_matched",
                "pictures_matched",
                "score_matched",
                "crashes_matched",
            )
        )
    ]
    counts = read(HERE / "route-matches.json")
    differing = [n for n in roads if n not in match]
    pictures = sum(expected[n]["fingerprint"]["pictures"] for n in match)
    decisions = sum(expected[n]["fingerprint"]["controls"] for n in match)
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
    with subprocess.Popen(args, stdin=subprocess.PIPE) as enc:
        for i in range(32 * FPS):
            t = i / FPS
            canvas = Image.new("RGB", (960, 600), PAPER)
            d = ImageDraw.Draw(canvas)
            if t < 11:
                heading = "Could the driver repeat a recorded turn?"
                sub = f"Road {roads[name]['seed']}. The earlier test changed one move. The new notebook drives the full race."
                start = roads[name]["events"][0]["frame"]
                tick = start - 4 + int(t * 7) if t < 7 else max(a.frames)
                left = expected[name]["expected_best"]
                right = roads[name]["attempts"][roads[name]["selected"]]["trial"][
                    "best"
                ]
                pair(
                    canvas,
                    d,
                    [a, b],
                    [tick] * 2,
                    ("Registered reference", "Independent Ubuntu race"),
                    [camera_detail(c, tick, agent) for c in (a, b)]
                    if t < 7
                    else [None, None],
                    ["Earlier recording", "New live run"]
                    if t < 7
                    else [
                        f"Expected finish   {left} points",
                        f"Actual finish   {right} points",
                    ],
                )
                footer = (
                    f"All {decisions:,} replies on {len(match)} roads matched their registered reference."
                    if len(match)
                    else "Each native run is compared against its registration."
                )
            elif t < 23:
                heading = "The car still finds the escape"
                sub = f"Road {row['seed']}. Both notebooks choose every move from their own game pictures."
                start = row["events"][0]["frame"]
                ticks = (
                    [start - 7 + int((t - 11) * 6)] * 2
                    if t < 18
                    else [
                        (old["crash_frames"] or [max(previous.frames)])[0],
                        (trial["crash_frames"] or [max(new.frames)])[0],
                    ]
                )
                caps = [
                    f"{r['cards'][0]} points at first crash"
                    if r["cards"]
                    else f"{r['best']} points at finish"
                    for r in (old, trial)
                ]
                pair(
                    canvas,
                    d,
                    [previous, new],
                    ticks,
                    ("Current contest notebook", "Two-tick notebook"),
                    [
                        camera_detail(c, tick, agent)
                        for c, tick in zip((previous, new), ticks, strict=True)
                    ]
                    if t < 18
                    else [None, None],
                    ["Original steering", "Shorter escape"] if t < 18 else caps,
                )
                footer = (
                    "Each reply covers 0.20 seconds. The new car moves sideways for 0.10 seconds."
                    if t < 18
                    else "Left stops at its first crash. Right stops at the end of the two-minute race."
                )
            else:
                heading = "Eight scores matched. Seven routes repeated."
                sub = "Each driver gets two minutes per road. The table adds its best life from each race."
                totals = r["totals_on_complete_pairs"]
                before = historical["totals_on_complete_pairs"]["trial"]
                cols = (34, 420, 590, 778)
                for x, value in zip(
                    cols,
                    ("Eight courses", "Current", "Earlier trial", "Two ticks"),
                    strict=True,
                ):
                    text(d, x, 166, value, 23, GREEN, True)
                for y, label, metric in (
                    (236, "Combined best scores", "best"),
                    (302, "Crashes", "crashes"),
                ):
                    for x, value in zip(
                        cols,
                        (
                            label,
                            f"{totals['release'][metric]:,}",
                            f"{before[metric]:,}",
                            f"{totals['trial'][metric]:,}",
                        ),
                        strict=True,
                    ):
                        text(d, x, y, value, 28, INK, True)
                text(
                    d,
                    34,
                    418,
                    f"{len(match)} of {len(roads)} registered paths matched every control and every picture.",
                    24,
                    INK,
                )
                footer = f"{pictures:,} matching game pictures. The references were published before the live races."
                if len(differing) == 1:
                    road = differing[0]
                    diff = counts[road]["difference"]
                    result = roads[road]["attempts"][roads[road]["selected"]]["trial"]
                    text(
                        d,
                        34,
                        473,
                        f"On the eighth road, {diff['differing_requests']} moves differed. It still finished at {result['best']} points.",
                        23,
                        INK,
                    )
            text(d, 35, 26, heading, 37, INK, True)
            text(d, 36, 78, sub, 18, MUTED)
            text(d, 36, 550, footer, 18, INK)
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Unable to encode the native comparison")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("root", "probes", "output"):
        p.add_argument(n, type=Path)
    p.add_argument(
        "--player",
        type=Path,
        help="Installed trial participant. Defaults to root/portable/installed.",
    )
    a = p.parse_args()
    film(
        a.root.resolve(),
        a.probes.resolve(),
        a.output.resolve(),
        (a.player or a.root / "portable/installed").resolve(),
    )
