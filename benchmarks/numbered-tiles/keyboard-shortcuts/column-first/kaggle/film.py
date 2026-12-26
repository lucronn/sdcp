"""Render the two original Linux cameras at their first different command and at the finish."""

import json
import subprocess
from argparse import ArgumentParser
from bisect import bisect_right
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw
from verify import KEYBOARD, read, save

STYLE = run_path(str(KEYBOARD.parent / "rectangular-boards/film.py"))
SIZE = (1080, 660)


def recording(root, case, role, evidence):
    game = root / f"{case}-{role}/game"
    images = {}
    for packet in read(game / "pictures.json"):
        for t, key in packet["recent"]:
            images[round(t * 20)] = game / "pictures" / (key + ".jpg")
    turns = {
        r["frame"]: r
        for line in (game / "turns.jsonl").read_bytes().splitlines()
        if (r := json.loads(line))
    }
    moves = [r["frame"] for r in read(evidence / (role + "-swaps.json"))]
    return images, turns, moves


def keyname(turn):
    if turn["tool"] == "press_key":
        return turn["params"]["key"].removeprefix("Arrow")
    return turn["tool"]


def render(case, root, evidence, movie):
    score = read(evidence / "score.json")
    left, right = [
        recording(root, case, role, evidence) for role in ("selected", "trial")
    ]
    if (
        score["case"] != case
        or not score["same_opening"]
        or left[0][4].stem != right[0][4].stem
    ):
        raise ValueError("Different opening pictures or scorecard")
    shared = sorted(left[0].keys() & right[0].keys())
    shared_turns = sorted(left[1].keys() & right[1].keys())
    fork = next(
        (
            t
            for t in shared_turns
            if left[1][t]["image_sha256"] == right[1][t]["image_sha256"]
            and (left[1][t]["tool"], left[1][t]["params"])
            != (right[1][t]["tool"], right[1][t]["params"])
        ),
        None,
    )
    winner = score["players"]
    finish = min(
        shared[-1],
        max(
            (round(r["won_s"] * 20) if r["won_s"] is not None else shared[-1])
            for r in winner.values()
        )
        + 4,
    )
    last = shared[bisect_right(shared, finish) - 1]
    names = [
        "Previous release" if case == "unseen" else "Selected release",
        "Saved by Kaggle",
    ]
    start = "A new four-by-four puzzle" if case == "unseen" else "The 63-move puzzle"
    sections = [
        (
            start,
            "Each player has its own organizer and sees its own game camera.",
            [4] * 40,
            "paused",
        )
    ]
    start_frame = 4
    final_heading = "The recorded finish"
    final_caption = (
        f"Left: {len(left[2])} verified slides. Right: {len(right[2])} verified slides."
    )
    if case == "unseen":
        audit = read(Path(__file__).with_name("distance.json"))
        tick = audit["first_slide_frame"]
        first = keyname(right[1][4])
        if (
            fork is not None
            or first != keyname(left[1][4])
            or audit["shuffle"] != score["shuffle"]
            or first != audit["first_key"].removeprefix("Arrow")
            or tick not in shared
            or len(left[2]) != len(right[2])
            or len(right[2]) != audit["after_first_slide"]["minimum_moves"] + 1
        ):
            raise ValueError(
                "The measured first slide or shortest-path result differs from these cameras"
            )
        before = audit["opening"]["minimum_moves"]
        after = audit["after_first_slide"]["minimum_moves"]
        sections = [
            (
                f"A {before}-slide opening",
                f"After the game, a full search found a {before}-slide finish from this picture.",
                [4] * 56,
                "paused",
            ),
            (
                "One arrow changed the minimum",
                f"Both pressed {first}. From this picture the shortest finish needs {after} more slides.",
                [tick] * 64,
                "paused",
            ),
        ]
        start_frame = tick
        final_heading = "No wasted slides after the first"
        final_caption = f"Both used {after + 1} slides. Once they pressed {first}, that was the minimum."
    if fork is not None:
        sections += [
            (
                "Playing the opening",
                "The counters advance only after a photographed legal slide.",
                [t for t in shared if 4 < t < fork and t % 4 == 0],
                "4× playback",
            ),
            (
                "Same picture. Different keys.",
                f"The left player presses {keyname(left[1][fork])}. The right player presses {keyname(right[1][fork])}.",
                [fork] * 62,
                "paused",
            ),
        ]
    sections.append(
        (
            "Follow the two boards",
            "Each arrow has to move the tile before the player can count it.",
            [t for t in shared if (fork or start_frame) < t <= last and t % 4 == 0],
            "4× playback",
        )
    )
    sections.append(
        (
            final_heading,
            final_caption,
            [last] * 55,
            "paused",
        )
    )
    from hashlib import sha256

    font = STYLE["FONT"]
    title, label, body, small = font(43, True), font(30, True), font(25), font(21)
    movie.parent.mkdir(parents=True, exist_ok=True)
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
        "1080x660",
        "-r",
        "20",
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(movie),
    ]
    frames = 0
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for heading, caption, ticks, speed in sections:
            for tick in ticks:
                screen = Image.new("RGB", SIZE, STYLE["PAPER"])
                draw = ImageDraw.Draw(screen)
                draw.text((44, 22), heading, font=title, fill=STYLE["INK"])
                draw.text((44, 85), caption, font=body, fill=STYLE["DIM"])
                draw.line((44, 135, 1036, 135), fill="#bac8bf", width=2)
                for x, name, role, (shots, _, swaps) in zip(
                    (273, 807), names, ("selected", "trial"), (left, right)
                ):
                    draw.text(
                        (x, 157), name, anchor="mt", font=label, fill=STYLE["INK"]
                    )
                    board = STYLE["board_crop"](shots[tick], 4, 4)
                    screen.paste(board, (x - board.width // 2, 350 - board.height // 2))
                    count = bisect_right(swaps, tick)
                    draw.text(
                        (x, 519),
                        f"{count} verified slide{'s' if count != 1 else ''}",
                        anchor="mt",
                        font=body,
                        fill=STYLE["DIM"],
                    )
                    won = winner[role]["won_s"]
                    if won is not None and tick >= round(won * 20):
                        draw.text(
                            (x, 559),
                            f"Solved at {won:.1f} s",
                            anchor="mt",
                            font=label,
                            fill=STYLE["GREEN"],
                        )
                draw.text(
                    (44, 620),
                    f"Linux   ·   Shuffle {score['shuffle']}   ·   Game clock {tick / 20:.2f} s   ·   {speed}",
                    font=small,
                    fill=STYLE["DIM"],
                )
                encoder.stdin.write(screen.tobytes())
                frames += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoding failed")
    return {
        "case": case,
        "shuffle": score["shuffle"],
        "camera": "two original Linux games",
        "frames": frames,
        "seconds": frames / 20,
        "first_different_keys_on_same_picture": None
        if fork is None
        else {
            "frame": fork,
            "seconds": fork / 20,
            "picture": left[1][fork]["image_sha256"],
            "left": keyname(left[1][fork]),
            "right": keyname(right[1][fork]),
        },
        "sha256": sha256(movie.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=("known", "unseen"))
    for name in ("games", "evidence", "movie", "receipt"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    save(a.receipt, render(a.case, a.games, a.evidence, a.movie))
