"""Play both previously unmeasured Ubuntu boards using the original two game cameras."""

import json
import subprocess
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw
from run import KEYBOARD, read

STYLE = run_path(str(KEYBOARD.parent / "rectangular-boards/film.py"))
FPS = 20


def camera(root, case, role):
    game = root / "games" / (case + "-" + role) / "game"
    pictures = {
        round(t * FPS): game / "pictures" / (digest + ".jpg")
        for packet in read(game / "pictures.json")
        for t, digest in packet["recent"]
    }
    moves = [
        s["frame"] for s in read(root / "evidence" / case / (role + "-swaps.json"))
    ]
    return pictures, moves


def render(root, dest):
    font = STYLE["FONT"]
    title, label, body, small = font(43, True), font(30, True), font(24), font(20)
    dest.parent.mkdir(parents=True, exist_ok=True)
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
        "1080x660",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    sections = []
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for case, caption in (
            ("fresh-a", "First unseen board"),
            ("fresh-b", "Second unseen board"),
        ):
            data = read(root / "evidence" / case / "result.json")
            if not data["identical_opening"]:
                raise ValueError("The two opening boards differ")
            roles = ("selected", "trial")
            cameras = [camera(root, case, role) for role in roles]
            common = sorted(cameras[0][0].keys() & cameras[1][0].keys())
            if (
                not common
                or cameras[0][0][common[0]].stem != cameras[1][0][common[0]].stem
            ):
                raise ValueError("The opening camera frames differ")
            games = [data["runs"][r] for r in roles]
            finishes = [
                round(g["won_s"] * FPS) if g["won_s"] is not None else common[-1]
                for g in games
            ]
            last = min(common[-1], max(finishes) + 3)
            counts = [len(moves) for _, moves in cameras]
            if counts != [g["confirmed_swaps"] for g in games]:
                raise ValueError("The score disagrees with the verified camera moves")
            change = counts[0] - counts[1]
            if all(g["complete"] for g in games):
                end_title = (
                    f"{abs(change)} fewer slides for "
                    + ("the candidate" if change > 0 else "the previous player")
                    if change
                    else f"Both finished in {counts[0]} slides"
                )
                end_line = f"Previous player   {counts[0]} slides in {games[0]['won_s']:.1f} s.    Candidate   {counts[1]} slides in {games[1]['won_s']:.1f} s."
            else:
                end_title = "Recorded first attempt"
                end_line = "The original scorecard identifies the incomplete camera or input record."
            phases = [
                (
                    caption,
                    "Both players start here, with the same arrow keys.",
                    [common[0]] * 30,
                    "Paused on the opening",
                ),
                (
                    caption,
                    "The counters advance only after the camera confirms a legal slide.",
                    [
                        tick
                        for tick in common
                        if tick <= last and (tick - common[0]) % 6 == 0
                    ],
                    "6× playback",
                ),
                (
                    end_title,
                    end_line,
                    [common[bisect_right(common, last) - 1]] * 55,
                    "Paused on the finish",
                ),
            ]
            first_frame = count
            for heading, desc, ticks, speed in phases:
                for tick in ticks:
                    image = Image.new("RGB", (1080, 660), STYLE["PAPER"])
                    draw = ImageDraw.Draw(image)
                    draw.text((44, 22), heading, font=title, fill=STYLE["INK"])
                    draw.text((44, 85), desc, font=body, fill=STYLE["DIM"])
                    draw.line((44, 135, 1036, 135), fill="#bac8bf", width=2)
                    for x, name, (images, moves), game, finish in zip(
                        (273, 807),
                        ("Previous player", "Native puzzle search"),
                        cameras,
                        games,
                        finishes,
                    ):
                        draw.text(
                            (x, 156), name, anchor="mt", font=label, fill=STYLE["INK"]
                        )
                        board = STYLE["board_crop"](images[tick], 4, 4)
                        image.paste(
                            board, (x - board.width // 2, 350 - board.height // 2)
                        )
                        num = bisect_right(moves, tick)
                        draw.text(
                            (x, 518),
                            f"{num} verified " + ("slide" if num == 1 else "slides"),
                            anchor="mt",
                            font=body,
                            fill=STYLE["DIM"],
                        )
                        if game["won_s"] is not None and tick >= finish:
                            draw.text(
                                (x, 559),
                                f"Solved at {game['won_s']:.1f} s",
                                anchor="mt",
                                font=label,
                                fill=STYLE["GREEN"],
                            )
                    draw.text(
                        (44, 620),
                        f"Ubuntu practice   ·   Board {data['shuffle']}   ·   Game clock {tick / FPS:.2f} s   ·   {speed}",
                        font=small,
                        fill=STYLE["DIM"],
                    )
                    encoder.stdin.write(image.tobytes())
                    count += 1
            sections.append(
                {
                    "case": case,
                    "seed": data["shuffle"],
                    "starts_at": first_frame / FPS,
                    "moves": counts,
                    "finishes": [g["won_s"] for g in games],
                }
            )
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the game replay")
    return {
        "source": "four original Ubuntu organizer cameras",
        "sections": sections,
        "width": 1080,
        "height": 660,
        "frames": count,
        "seconds": count / FPS,
        "sha256": sha256(dest.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("root", "movie", "receipt"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    receipt = render(args.root, args.movie)
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n")
