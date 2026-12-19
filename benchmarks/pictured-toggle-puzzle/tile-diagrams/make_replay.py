"""Render the real fixed-board comparison and one first-use prediction from its input log."""

import json
import math
import subprocess
import sys
from bisect import bisect_right
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from check_games import board_state, read, read_run, settled_state

HERE = Path(__file__).resolve().parent
W, H, FPS, SPEED = 1000, 596, 15, 3
PAPER, INK, MUTED, GREEN = "#f5f2ea", "#152423", "#475954", "#087459"


def caption(draw, xy, words, size, color=INK):
    draw.text(xy, words, font=ImageFont.load_default(size=size), fill=color)


def load_run(name):
    folder = HERE / name
    rows, images, result, predictions, _, final = read_run(folder)
    started = rows[0]["ns"]
    return {
        "rows": rows,
        "images": images,
        "predictions": predictions,
        "final": final,
        "times": [(r["ns"] - started) / 1e9 for r in rows],
        "clicks": [
            (int(r["input"]["up"]["end_ns"]) - started) / 1e9
            for r in rows
            if "input" in r
        ],
        "final_time": (result["final_ns"] - started) / 1e9,
        "window_closed": (read(folder / "job.json")["end_ns"] - started) / 1e9,
        "status": Image.open(folder / "status-after.png").convert("RGB"),
        "moves": read(folder / "status-reads.json")["after"]["moves"],
    }


def example(game):
    rows = game["rows"]
    pictures = game["images"]
    predicted = {p["frame"]: p for p in game["predictions"]}
    clicks = [i for i, r in enumerate(rows) if "input" in r]
    seen, examples = set(), []
    for number, (i, following) in enumerate(zip(clicks, clicks[1:]), 1):
        row = rows[i]
        point = row["params"]
        cell = (point["y"] - 4) // 48 * 5 + (point["x"] - 4) // 48
        forecast = predicted.get(row["frame"])
        if (
            cell not in seen
            and forecast
            and forecast["source"] == "diagram"
            and forecast["calibrated"]
        ):
            assert forecast["cell"] == cell and forecast["made_ns"] < int(
                row["input"]["pointer"]["start_ns"]
            )
            for j in range(i + 1, following):
                a, b = rows[j : j + 2]
                if a["source_frame"] != b["source_frame"] and all(
                    settled_state(pictures[r["image"]], 5) == forecast["expected"]
                    for r in (a, b)
                ):
                    examples.append(
                        {
                            "click_number": number,
                            "cell": cell,
                            "before_picture": row["image"],
                            "first_confirmation_picture": a["image"],
                            "after_picture": b["image"],
                            "confirming_source_frames": [
                                a["source_frame"],
                                b["source_frame"],
                            ],
                            "predicted_ns": forecast["made_ns"],
                            "pointer_start_ns": int(
                                row["input"]["pointer"]["start_ns"]
                            ),
                            "confirmed_ns": b["ns"],
                            "expected": forecast["expected"],
                            "changed": forecast["effect"].bit_count(),
                        }
                    )
                    break
        seen.add(cell)
    return max(examples, key=lambda e: (e["changed"], -e["click_number"]))


def proof(game, move):
    before, after = (
        game["images"][move[k]] for k in ("before_picture", "after_picture")
    )
    state = move["expected"]
    assert (
        board_state(after, 5) == state
        and (board_state(before, 5) ^ state).bit_count() == move["changed"]
    )
    c = move["cell"]
    x, y = 4 + (c % 5) * 48, 4 + (c // 5) * 48
    icon = before.crop((x + 4, y + 4, x + 44, y + 44))
    pred = Image.new("RGB", (240, 240), "#929292")
    grid = ImageDraw.Draw(pred)
    for cell in range(25):
        y, x = divmod(cell, 5)
        grid.rectangle(
            (x * 48 + 1, y * 48 + 1, x * 48 + 47, y * 48 + 47),
            fill="#fbfbfb" if state & (1 << cell) else "#454545",
        )
    page = Image.new("RGB", (W, H), PAPER)
    pen = ImageDraw.Draw(page)
    caption(pen, (44, 24), "The clue was printed on the tile", 40)
    caption(
        pen,
        (46, 82),
        f"Click {move['click_number']}  /  first visit to row {c // 5 + 1}, column {c % 5 + 1}",
        23,
        MUTED,
    )
    for j, (label, pic) in enumerate(
        (
            ("Tile detail", icon),
            ("Predicted before click", pred),
            ("Next settled board", after.crop((4, 4, 244, 244))),
        )
    ):
        px = 44 + 310 * j
        caption(pen, (px, 158), label, 22)
        page.paste(pic.resize((268, 268), Image.Resampling.NEAREST), (px, 201))
    delay = (move["confirmed_ns"] - move["predicted_ns"]) / 1e9
    caption(
        pen,
        (44, 500),
        f"{move['changed']} squares changed. All 25 squares matched the prediction.",
        27,
        GREEN,
    )
    caption(
        pen,
        (44, 551),
        f"Two VM pictures confirmed the board within {delay:.2f} seconds.",
        20,
        MUTED,
    )
    return page


def comparison(games, clock):
    page = Image.new("RGB", (W, H), PAPER)
    pen = ImageDraw.Draw(page)
    caption(pen, (42, 21), "Same puzzle, fewer moves", 39)
    caption(
        pen,
        (44, 77),
        "Simon Tatham's Flip   /   fresh board   /   both recordings at 3x speed",
        21,
        MUTED,
    )
    pen.line((500, 135, 500, 535), fill="#c5cbc5", width=1)
    for j, (g, name) in enumerate(
        zip(games, ("Previous player", "Reads the tile diagram"), strict=True)
    ):
        px = 79 + 493 * j
        caption(pen, (px, 126), name, 26, GREEN if j else INK)
        idx = bisect_right(g["times"], clock) - 1
        pic = (
            g["images"][g["rows"][idx]["image"]]
            if clock < g["final_time"]
            else g["final"]
        )
        page.paste(pic.resize((314, 314), Image.Resampling.NEAREST), (px, 170))
        presses = bisect_right(g["clicks"], clock)
        caption(
            pen,
            (px, 495),
            f"{presses} physical click" + ("" if presses == 1 else "s"),
            25,
        )
        if clock >= g["window_closed"]:
            page.paste(g["status"].resize((250, 39)), (px, 537))
    return page


def render():
    old, new = (load_run("new-fixed-" + tag) for tag in ("parent", "trial"))
    assert old["moves"] == len(old["clicks"]) and new["moves"] == len(new["clicks"])
    move = example(new)
    detail = proof(new, move)
    detail.save(HERE / "first-click.png")
    with subprocess.Popen(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            f"{W}x{H}",
            "-framerate",
            str(FPS),
            "-i",
            "pipe:0",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-movflags",
            "+faststart",
            str(HERE / "replay.mp4"),
        ],
        stdin=subprocess.PIPE,
    ) as enc:
        timeline = math.ceil(
            max(old["window_closed"], new["window_closed"]) * FPS / SPEED
        )
        for frame in range(timeline + FPS):
            enc.stdin.write(comparison((old, new), frame * SPEED / FPS).tobytes())
        for _ in range(FPS * 4):
            enc.stdin.write(detail.tobytes())
        enc.stdin.close()
        assert enc.wait() == 0
    return move


def check():
    game = load_run("new-fixed-trial")
    move = example(game)
    published = Image.open(HERE / "first-click.png").convert("RGB")
    derived = proof(game, move)
    for panel in range(3):
        x = 44 + 310 * panel
        box = (x, 201, x + 268, 469)
        assert published.crop(box).tobytes() == derived.crop(box).tobytes()
    return move


if __name__ == "__main__":
    print(json.dumps(check() if sys.argv[1:] == ["--check"] else render(), indent=2))
