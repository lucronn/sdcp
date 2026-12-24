"""Show the camera evidence and full-decision timings of the score-strip change."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

from score_strip_census import HERE, can_hold_five_square, read

sys.path.insert(0, str(HERE.parent / "hold-the-racing-escape"))
from escape_film import Camera, FPS, GREEN, INK, MUTED, PAPER, text


def score_detail(camera, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")["trial"]["agent"]
    )
    for frame in range(440, 520, 4):
        key = camera.frames[frame]
        raw = (camera.folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        track = agent.track_image(raw)
        blue = agent.race_colors(track).pickups
        strip = (10, 8, 64, 24)
        area = (5, 3, 69, 29)
        if blue.crop(strip).getbbox() and not can_hold_five_square(blue.crop(area)):
            assert not agent.race_pickups_under_score(blue).crop(strip).getbbox()
            assert (
                not agent.solid_racing_marks(blue.crop(area))
                .crop((5, 5, 59, 21))
                .getbbox()
            )
            return frame, track, track.crop(strip)
    raise ValueError("No eligible score crop in this camera interval")


def film(work, player, kit, output):
    roads = read(HERE / "fresh-roads.json")["roads"]
    name = "strip2"
    row = roads[name]
    scores = row["attempts"][row["selected"]]
    cams = [
        Camera(work / row["selected"] / name / (name + "-" + r))
        for r in ("release", "trial")
    ]
    assert row["complete"] and cams[0].frames == cams[1].frames
    frame, track, cropped = score_detail(cams[0], player, kit)
    census = list(read(HERE / "score-strip-eligibility.json").values())
    skipped = sum(r["excluded_solid_refill"] for r in census)
    checks = sum(r["nonempty_strips"] for r in census)
    times = [read(HERE / n)["timing"] for n in ("timing.json", "linux-timing.json")]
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
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for i in range(FPS * 27):
            seconds = i / FPS
            canvas = Image.new("RGB", (960, 600), PAPER)
            d = ImageDraw.Draw(canvas)
            if seconds < 9:
                tick = 400 + round(seconds * 20)
                text(d, 36, 35, "Can the racer do the same work faster?", 39, INK, True)
                text(
                    d,
                    36,
                    94,
                    f"Two independent drives on road {row['seed']} at {tick / 20:.1f} seconds.",
                    23,
                    MUTED,
                )
                for x, cam, label, role in zip(
                    (40, 519),
                    cams,
                    ("Original", "New reader"),
                    ("release", "trial"),
                    strict=True,
                ):
                    text(d, x, 157, label, 24, GREEN, True)
                    canvas.paste(cam.at(tick, 311), (x, 196))
                    text(
                        d,
                        x,
                        530,
                        f"Final score   {scores[role]['final']}",
                        24,
                        INK,
                        True,
                    )
            elif seconds < 18:
                text(d, 36, 35, "The score and the fuel are both blue", 39, INK, True)
                text(
                    d,
                    36,
                    95,
                    f"Road {row['seed']} at {frame / 20:.1f} seconds. This is the picture the driver read.",
                    21,
                    MUTED,
                )
                board = track.resize((346, 346), Image.Resampling.NEAREST)
                b = ImageDraw.Draw(board)
                b.rectangle(
                    tuple(round(v * 346 / 256) for v in (10, 8, 64, 24)),
                    outline="#9a3446",
                    width=2,
                )
                canvas.paste(board, (40, 157))
                text(d, 431, 166, "Score area, enlarged", 24, GREEN, True)
                canvas.paste(
                    cropped.resize((378, 112), Image.Resampling.NEAREST), (431, 212)
                )
                text(d, 431, 361, "A refill needs a solid center.", 26, INK, True)
                text(d, 431, 415, "These digits have none. The driver", 22, MUTED)
                text(d, 431, 450, "can skip the longer search.", 22, MUTED)
                text(
                    d,
                    40,
                    539,
                    f"That shortcut applied on {skipped:,} of {checks:,} checks in eight recorded races.",
                    23,
                    INK,
                )
            else:
                text(d, 36, 35, "CPU time for 4,792 steering decisions", 39, INK, True)
                text(
                    d,
                    36,
                    98,
                    "Times are the median of four passes over the same eight races.",
                    23,
                    MUTED,
                )
                for y, label, t in zip(
                    (174, 337), ("Apple M4", "Ubuntu x86-64"), times, strict=True
                ):
                    a, b = (t[r]["total_cpu_ms"] / 1000 for r in ("release", "trial"))
                    text(d, 40, y, label, 27, GREEN, True)
                    text(d, 401, y, f"{a:.2f} s  →  {b:.2f} s", 28, INK, True)
                    text(d, 745, y, f"−{100 * (1 - b / a):.1f}%", 29, GREEN, True)
                    for j, (value, caption, color) in enumerate(
                        ((a, "Original", "#777b78"), (b, "New", GREEN))
                    ):
                        yy = y + 54 + 36 * j
                        text(d, 40, yy, caption, 18, MUTED)
                        d.rectangle(
                            (143, yy + 3, 143 + round(value * 50), yy + 15), fill=color
                        )
                text(
                    d,
                    40,
                    535,
                    "Every recorded steering decision and refill mask matched on both hosts.",
                    23,
                    INK,
                )
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for value in ("work", "player", "kit", "output"):
        p.add_argument(value, type=Path)
    a = p.parse_args()
    film(a.work.resolve(), a.player.resolve(), a.kit.resolve(), a.output.resolve())
