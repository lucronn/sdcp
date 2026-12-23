"""Render two controlled race comparisons and the measured notebook replay timings."""

import json
import subprocess
import sys
from argparse import ArgumentParser
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hold-the-racing-escape"))
from escape_film import Camera, FPS, INK, GREEN, MUTED, PAPER, pair, text


def caption(life):
    return f"{life['score']} points  ·  " + ("crash" if life["crashed"] else "finish")


def film(root, out):
    result = json.loads((HERE / "results.json").read_bytes())
    speed = json.loads((HERE / "timings.json").read_bytes())["summary"]
    linux = json.loads((HERE / "timings-linux.json").read_bytes())["summary"]
    assert result["complete"]
    roads = list(result["roads"])
    cameras = {}
    for road in roads:
        cameras[road] = [
            Camera(root / result["selected"][role + "-" + road] / (road + "-player"))
            for role in ("selected", "turn")
        ]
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
        for i in range(44 * FPS):
            sec = i / FPS
            frame = Image.new("RGB", (960, 600), PAPER)
            d = ImageDraw.Draw(frame)
            if sec < 36:
                road = roads[int(sec // 18)]
                item = result["roads"][road]
                elapsed = sec % 18
                cams = cameras[road]
                lives = [item["selected_life"], item["changed_life"]]
                roles = ("Current driver", "One changed turn")
                f = item["own_camera"]["changes"][0]["frame"]
                if elapsed < 7:
                    tick = f - 4 + int(elapsed * 4)
                    samples = [
                        item["windows"][k][str(tick)] for k in ("selected", "turn")
                    ]
                    labels = [
                        f"Gauge   {v['filled_rows']} / 16"
                        if v.get("clear")
                        else "Gauge obscured"
                        for v in samples
                    ]
                    title = "One turn before the crash"
                    sub = f"Road {item['seed']}  ·  The cars share every frame until the changed steering takes effect."
                    footer = (
                        "Idle, right, right, idle."
                        if road == "held6"
                        else "Idle, right, right, down."
                    )
                    footer += " Each tick lasts 0.05 seconds."
                    pair(frame, d, cams, [tick, tick], roles, samples, labels)
                elif elapsed < 13:
                    tick = f + 24 + int((elapsed - 7) * 20)
                    title = "Six seconds on the road"
                    sub = "Both cameras run at game speed. The ordinary driver is choosing all subsequent moves."
                    labels = [
                        ("First life" if tick < v["frame"] else "After the first crash")
                        for v in lives
                    ]
                    pair(frame, d, cams, [tick, tick], roles, [None, None], labels)
                    footer = f"Practice road {item['seed']}"
                else:
                    title = "Where each first life ended"
                    sub = "Each camera stops at its own crash card or at the two-minute limit."
                    ticks = [
                        v["frame"] if v["crashed"] else max(c.frames)
                        for v, c in zip(lives, cams, strict=True)
                    ]
                    pair(
                        frame,
                        d,
                        cams,
                        ticks,
                        roles,
                        [None, None],
                        [caption(v) for v in lives],
                    )
                    footer = "    ·    ".join(
                        f"{label}: best {r['best']}, {len(r['cards'])} crash"
                        + ("" if len(r["cards"]) == 1 else "es")
                        for label, r in zip(
                            ("Current driver", "Changed turn"),
                            [
                                result["attempts"][result["selected"][k + "-" + road]]
                                for k in ("selected", "turn")
                            ],
                            strict=True,
                        )
                    )
            else:
                title = "The same steering, less time thinking"
                sub = "Separate test on two recorded races. Time inside the notebook on the 14 turns that needed a search."
                for x, label in (
                    (40, "Median decision CPU"),
                    (415, "Original"),
                    (682, "Faster search"),
                ):
                    text(d, x, 166, label, 22, GREEN, True)
                for y, host, data in ((235, "Mac", speed), (325, "Ubuntu", linux)):
                    text(d, 40, y, host, 30, INK, True)
                    for x, role in ((415, "original"), (682, "ranked")):
                        value = data["per_frame_medians"][role]["step_ms"]
                        text(d, x, y, f"{value:.2f} ms", 30, INK, True)
                text(
                    d,
                    40,
                    425,
                    f"All {speed['unique_decisions']:,} steering decisions matched.",
                    29,
                    INK,
                    True,
                )
                footer = "Six paired passes on each host. Camera delivery and rendering are outside this timer."
            text(d, 38, 24, title, 38, INK, True)
            text(d, 39, 77, sub, 17, MUTED)
            text(d, 39, 552, footer, 18, INK)
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Unable to encode the comparison")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("recordings", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    film(a.recordings, a.output)
