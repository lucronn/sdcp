"""Show where the two native camera histories rejoin below the scoreboard."""

import argparse
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw
from movie import Camera, FPS, GREEN, INK, MUTED, PAPER, text, read

HERE = Path(__file__).resolve().parent


def render(root, original, out):
    name = "order4"
    recorded = read(HERE / "playfield-rejoin.json")
    data = recorded["roads"][name]
    road = recorded["bounds_xyxy"]
    shared = max(data["shared_intervals"], key=lambda r: r["frames"])
    old, new = [
        Camera(r / "primary" / name / (name + "-trial")) for r in (original, root)
    ]
    split = shared["first_changed_choice"]["frame"]
    crash = read(HERE / "outcome.json")["known"][name]["scores"]["sustained"][
        "first_crash"
    ]
    votes = shared["matching_initial_replies"]
    programs = shared["first_changed_choice"]["applied_keys"]

    def program(keys):
        return " · ".join(
            "+".join(key.removeprefix("Arrow").lower() for key in tick) or "wait"
            for tick in keys
        )

    w, h = 1280, 720
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for i in range(18 * FPS):
            image = Image.new("RGB", (w, h), PAPER)
            d = ImageDraw.Draw(image)
            if i < 8 * FPS:
                tick = shared["first"] + i * (shared["frames"] - 1) // (8 * FPS - 1)
                title = (
                    f"{shared['frames']} pictures. The roads matched pixel for pixel."
                )
                label = f"{shared['frames'] / FPS:.1f} seconds in 8 seconds"
                caption = f"The full pictures matched {shared['matching_full_pictures']} times. The outlined road and car matched all {shared['frames']}."
            elif i < 13 * FPS:
                tick = split - 2 * FPS + i - 8 * FPS
                title = f"The cars choose differently at {split / FPS:.2f} seconds."
                label = "Original speed"
                caption = f"The first {votes} replies in the shared stretch matched. The next choice changed while the road still matched."
            else:
                tick = crash - 2 * FPS + i - 13 * FPS
                title = f"At {crash / FPS:.2f} seconds one car crashes."
                label = "Original speed"
                caption = "The previous stripe driver finished with 676 points. The revised driver finished with 610."
            text(d, 42, 26, title, 43, bold=True)
            text(
                d,
                44,
                100,
                f"Road 724794   /   Game clock {tick / FPS:.2f} seconds   /   {label}",
                26,
                MUTED,
            )
            same = any(
                s["first"] <= tick <= s["last"] for s in data["shared_intervals"]
            )
            for x, cam, driver in [
                (100, old, "Previous stripe rule"),
                (734, new, "Clear repeated contact"),
            ]:
                text(d, x, 167, driver, 29, bold=True)
                size = 380
                y = 215
                image.paste(cam.at(tick, size), (x, y))
                # The camera image here is the original 512-square playfield, resized to fit.
                crop_top = y + (road[1] - 64) * size // 512
                d.rectangle(
                    (x, crop_top, x + size - 1, y + size - 1),
                    outline=GREEN if same else MUTED,
                    width=3,
                )
                if 8 * FPS <= i < 13 * FPS:
                    text(d, x, 608, program(programs[int(cam is new)]), 25, INK, True)
            text(d, 44, 650, caption, 22, INK)
            proc.stdin.write(image.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("current", "prior", "output"):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    render(a.current.resolve(), a.prior.resolve(), a.output.resolve())
