"""Render the installed flights and overlay both position readings on one paused frame."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image

from localization import HERE, STUDY, centers, density_map, playback
from movie import GOLD, GREY, LIME, label, page


def flight_pictures(archive, result):
    with tarfile.open(archive, "r:gz") as bundle:
        case = "cases/holdout-a-parent/"
        receipt = json.load(bundle.extractfile(case + "practice.json"))
        assert (receipt["seed"], receipt["notebook_sha256"]) == (
            result["seed"],
            result["notebook"],
        )
        rows = {
            row["frame"]: row
            for row in map(json.loads, bundle.extractfile(case + "turns.jsonl"))
            if 16 <= row["frame"] <= 88
        }
        paths = {"pictures/" + row["image_sha256"] + ".jpg" for row in rows.values()}
        photos = {}
        # Read the selected JPEGs in archive order to avoid repeated gzip seeks.
        for member in bundle.getmembers():
            if member.name in paths:
                data = bundle.extractfile(member).read()
                key = sha256(data).hexdigest()
                assert member.name == f"pictures/{key}.jpg"
                photos[key] = data
    return {frame: photos[row["image_sha256"]] for frame, row in rows.items()}


def frame_card(frame, pictures, module):
    paused = frame == 64
    card, draw = page(
        "Where is the center of this ship?" if paused else "One ship, two computers."
    )
    for host, x in (("mac", 48), ("linux", 660)):
        data = pictures[host][frame]
        board, _ = module.game_frame(data)
        density, white = density_map(module, board)
        installed, trial = centers(density)
        assert installed == module.player_ship(*board.split(), white)
        label(draw, (x, 189), "Mac" if host == "mac" else "Linux", 36, bold=True)
        with Image.open(BytesIO(data)) as image:
            scale = image.width / board.width
            if paused:
                # Both hosts use the same native crop, enlarged fourfold.
                left, top, right, bottom = 132, 444, 272, 522
                detail = image.crop((left, top, right, bottom)).resize(
                    (560, 312), Image.Resampling.NEAREST
                )
                card.paste(detail, (x, 242))
                for point, color, is_old in (
                    (installed, GOLD, True),
                    (trial, LIME, False),
                ):
                    px = x + round(((point[0] + 0.5) * scale - left) * 4)
                    py = 242 + round(((point[1] + 0.5) * scale - top) * 4)
                    start, end = (px - 71, px - 7) if is_old else (px + 7, px + 71)
                    draw.line((start, py, end, py), fill=color, width=4)
                    draw.line(
                        (
                            end if is_old else start,
                            py - 6,
                            end if is_old else start,
                            py + 6,
                        ),
                        fill=color,
                        width=4,
                    )
                label(draw, (x, 574), f"Brightest point   y = {installed[1]}", 28, GOLD)
                label(draw, (x, 615), f"Center of patch   y = {trial[1]}", 28, LIME)
            else:
                arena = image.crop((0, 0, image.width, image.width * 9 // 16))
                card.paste(arena.resize((560, 315), Image.Resampling.LANCZOS), (x, 242))
                if installed:
                    cx = x + round((installed[0] + 0.5) * 560 / board.width)
                    cy = 242 + round((installed[1] + 0.5) * 560 / board.width)
                    draw.ellipse(
                        (cx - 14, cy - 14, cx + 14, cy + 14), outline=GOLD, width=2
                    )
    if paused:
        label(
            draw,
            (48, 673),
            "3.2 seconds  /  y is the vertical position on a 200-pixel-wide board.",
            22,
            GREY,
        )
    else:
        label(draw, (48, 584), f"Game clock   {frame / 20:.1f} s", 30, GREY)
        label(
            draw,
            (48, 640),
            "Same starting seed. Each circle follows the installed reader.",
            26,
        )
    return card


def result_card():
    card, draw = page("How far off was each reading?")
    label(
        draw,
        (48, 194),
        "Average distance from the center measured in the original full-size picture",
        29,
    )
    for x, title in (
        (48, "Host"),
        (270, "Frames"),
        (550, "Brightest point"),
        (900, "Center of patch"),
    ):
        label(draw, (x, 305), title, 29, GREY)
    for host, y in (("mac", 372), ("linux", 460)):
        result = json.loads((HERE / f"{host}-localization.json").read_bytes())
        assert result["passed"] and result["coverage_changes"] == 0
        label(draw, (48, y), "Mac" if host == "mac" else "Linux", 41, bold=True)
        label(draw, (270, y), str(result["eligible"]), 41, bold=True)
        label(
            draw,
            (550, y),
            f"{result['installed_error']['mean']:.2f} px",
            41,
            GOLD,
            bold=True,
        )
        label(
            draw,
            (900, y),
            f"{result['trial_error']['mean']:.2f} px",
            41,
            LIME,
            bold=True,
        )
    draw.line((48, 548, 1232, 548), fill=GREY, width=1)
    label(
        draw,
        (48, 593),
        "Measured on a separate flight. Both readers found the ship equally often.",
        29,
    )
    label(
        draw,
        (48, 661),
        "Distances are in pixels on the reduced board the player uses.",
        23,
        GREY,
    )
    return card


def render(mac, linux, output):
    result = json.loads((HERE / "result.json").read_bytes())
    books = {"parent": STUDY.parent / "flood-input-recovery/startup/candidate.ipynb"}
    frozen = json.loads((STUDY / "freeze.json").read_bytes())
    pictures = {
        name: flight_pictures(archive, result)
        for name, archive in (("mac", mac), ("linux", linux))
    }
    for host, photos in pictures.items():
        assert sha256(photos[64]).hexdigest() == result["pictures"][host][1]
    with TemporaryDirectory() as folder, playback.players(books, frozen) as modules:
        path = Path(folder)
        # One actual decision photo per 0.2 game seconds. Hold the annotated frame for four seconds.
        frames = [*range(16, 64, 4), *([64] * 20), *range(68, 89, 4), *([None] * 23)]
        for number in dict.fromkeys(frames):
            image = (
                frame_card(number, pictures, modules["parent"])
                if number is not None
                else result_card()
            )
            image.save(path / f"source-{number}.png")
        for i, number in enumerate(frames):
            (path / f"{i:03}.png").hardlink_to(path / f"source-{number}.png")
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-framerate",
                "5",
                "-i",
                str(path / "%03d.png"),
                "-vf",
                "fps=25",
                "-c:v",
                "libx264",
                "-crf",
                "19",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(output),
            ],
            check=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mac", type=Path)
    parser.add_argument("linux", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.mac, args.linux, args.output)
