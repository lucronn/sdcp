"""Render the original paired Reversi cameras. Run film.py PAIRS SDCP_PROGRESS OUTPUT.mp4."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw, ImageFont


FPS = 20
SIZE = 976, 732
BOARD = 418
ORIGINS = (44, 514)
TOP = 166
INK = "#172e47"
SUB = "#425b72"
BLUE = "#174dc9"
LINE = "#cbd6e1"
BLACK = "#0e151e"
SEARCH = {
    "baseline": (45_000, "9e28988e168fdb3cba2bf83275207e6c4998c8503290afd31d96d0bc5af8630d"),
    "trial": (450_000, "7b81be5321f16ff287059382b6ab78801d5066b1cf73bbfe5ed09a5b38a29b00"),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load_game(folder, role, judge):
    card = json.loads((folder / "result.json").read_bytes())
    inputs = card["inputs"]
    assert card["passed"] and card["eligible"] and card["terminal"] and not card["archived"]
    assert card["turns"] == 299 and card["frames"] == 1196 and card["following_acknowledgments"] == 298
    assert not card["unreconciled_frames"] and card["verified_requests"] == 299
    assert card["case"] == "original" and card["seed"] == inputs["seed"] == 2321638015
    assert inputs["native_sources"]["disc_search_v1.so"] == SEARCH[role][1]
    assert inputs["description"].startswith("You play black.") and inputs["viewport"] == [900, 820]
    assert digest(judge) == inputs["public"]["disc-placement/assess.py"]
    audit = run_path(str(judge))
    x, y, pitch = card["review_grid"]
    assert pitch == 52
    box = x - 1, y - 1, x + 8 * pitch + 1, y + 8 * pitch + 1
    folder = folder / "game"
    ledger = folder / "pictures.json"
    assert digest(ledger) == card["evidence"]["pictures.json"]

    @lru_cache(maxsize=96)
    def photograph(key):
        raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        board = audit["cells"](raw, (x, y, pitch))
        assert "?" not in board
        with Image.open(BytesIO(raw)) as jpeg:
            assert list(jpeg.size) == inputs["viewport"]
            image = jpeg.crop(box).convert("RGB")
        assert image.size == (BOARD, BOARD)
        return image, board

    positions = {1: card["first"]}
    expected = card["first"]["board"]
    for event in card["history"]:
        expected = audit["moves"](expected, event["side"])[event["cell"]]
        assert expected == event["board"]
        positions[event["pictured_frame"]] = event
    assert expected == card["last"]["board"] and len(card["history"]) == 60
    assert not any(audit["moves"](expected, side) for side in ("B", "W"))
    assert card["last_visible_count"] == dict(black=expected.count("B"), white=expected.count("W"))
    frames = []
    packets = json.loads(ledger.read_bytes())
    for packet in packets:
        for seconds, key in packet["recent"]:
            tick = len(frames) + 1
            assert seconds == tick / FPS
            image, board = photograph(key)
            if tick in positions:
                assert key == positions[tick]["image"]
                expected = positions[tick]["board"]
            assert board == expected, (role, tick)
            frames.append((image, board))
    assert len(frames) == 1196
    return card, frames


@lru_cache(maxsize=24)
def font(folder, family, size):
    return ImageFont.truetype(str(folder / (family + ".ttf")), size)


def disc(black):
    image = Image.new("RGB", (96, 96), "white")
    ImageDraw.Draw(image).ellipse((4, 4, 91, 91), fill=BLACK if black else "white",
                                  width=6, outline=BLACK if black else SUB)
    return image.resize((24, 24), Image.Resampling.LANCZOS)


def layout(fonts):
    canvas = Image.new("RGB", SIZE, "white")
    draw = ImageDraw.Draw(canvas)
    plain = font(fonts, "dm-sans", 20)
    draw.text((44, 14), "Reversi", font=font(fonts, "dm-sans-bold", 42), fill=INK)
    draw.text((45, 68), "Same seed and opponent. SDCP plays black in both games.", font=plain, fill=SUB)
    draw.text((932, 68), "Game time", anchor="ra", font=plain, fill=SUB)
    draw.line((44, 108, 932, 108), fill=LINE)
    draw.line((488, 125, 488, 648), fill=LINE)
    for i, (x, role) in enumerate(zip(ORIGINS, SEARCH)):
        budget = f"{SEARCH[role][0]:,}"
        heading = font(fonts, "barlow-semibold", 36)
        draw.text((x, 150), "Up to", font=plain, fill=SUB, anchor="ls")
        draw.text((x + 61, 151), budget, font=heading, fill=BLUE if i else INK, anchor="ls")
        draw.text((x + draw.textlength(budget, font=heading) + 71, 150), "nodes per move",
                  font=plain, fill=SUB, anchor="ls")
        canvas.paste(disc(True), (x, 599))
        draw.text((x + 31, 612), "Black", font=plain, fill=INK, anchor="lm")
        canvas.paste(disc(False), (x + BOARD - 24, 599))
        draw.text((x + BOARD - 31, 612), "White", font=plain, fill=INK, anchor="rm")
    return canvas


def render(background, fonts, frames, tick, caption, final):
    canvas = background.copy()
    draw = ImageDraw.Draw(canvas)
    timer = font(fonts, "barlow-semibold", 39)
    draw.text((932, 53), f"{tick / FPS:.2f} s", fill=INK, font=timer, anchor="rs")
    for x, camera in zip(ORIGINS, frames):
        image, board = camera[tick - 1]
        canvas.paste(image, (x, TOP))
        black, white = board.count("B"), board.count("W")
        score = font(fonts, "barlow-semibold", 36)
        draw.text((x + 91, 609), str(black), font=score, fill=BLACK, anchor="lm")
        draw.text((x + BOARD - 98, 609), str(white), font=score, fill=BLACK, anchor="rm")
        if final:
            outcome = "Black wins" if black > white else "White wins"
            draw.text((x + BOARD // 2, 612), outcome, font=font(fonts, "dm-sans-bold", 21),
                      fill=BLUE if black > white else SUB, anchor="mm")
        split = x + round(BOARD * black / (black + white))
        draw.rectangle((x, 640, x + BOARD - 1, 649), fill="white", outline="#9bafc1", width=1)
        draw.rectangle((x, 640, split - 1, 649), fill=BLACK)
    draw.text((SIZE[0] // 2, 690), caption, fill=INK, anchor="mm", font=font(fonts, "dm-sans-bold", 24))
    return canvas


def captions(left, right):
    assert left["first"] == right["first"]
    assert [h["board"] for h in left["history"][:2]] == [h["board"] for h in right["history"][:2]]
    second = [g["history"][2] for g in (left, right)]
    assert [(h["pictured_frame"], h["side"], h["cell"]) for h in second] == [(26, "B", 45), (26, "B", 44)]
    moves = {h["pictured_frame"]: h for h in right["history"]}
    assert moves[388]["board"].count("B") == 17 and moves[388]["board"].count("W") == 35
    assert moves[394]["side"] == "B" and len(moves[394]["flips"]) == 9
    assert moves[394]["board"].count("B") == 27 and moves[394]["board"].count("W") == 26
    assert (left["margin"], right["margin"]) == (-2, 30)
    return {
        1: "Both games start with the same moves.",
        26: "Black’s second move differs by one square.",
        115: "I gave the search on the right ten times the budget.",
        264: "The final disc count decides the winner.",
        388: "With 12 squares left, black trails by 18 on the right.",
        394: "One move on the right flips nine discs, turning 17–35 into 27–26.",
        486: "Black lost by 2 discs on the left and won by 30 on the right.",
    }


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("pairs", "progress", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and supply a new output path")
    fonts = args.progress / "site/fonts"
    judge = args.progress / "benchmarks/disc-placement/assess.py"
    games = [load_game(args.pairs / role / "original", role, judge) for role in SEARCH]
    cards, cameras = zip(*games)
    for field in ("seed", "description", "controls", "viewport", "revision", "archive", "sdk", "registry"):
        assert cards[0]["inputs"][field] == cards[1]["inputs"][field]
    text = captions(*cards)
    last = max(card["last"]["frame"] for card in cards)
    assert last == 486
    # Repeat real images at editorial pauses. The SDK time and counts stay fixed.
    pauses = {26: 14, 388: 30, 394: 10, last: 60}
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(args.output)]
    background = layout(fonts)
    caption = ""
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for tick in range(1, last + 1):
            caption = text.get(tick, caption)
            frame = render(background, fonts, cameras, tick, caption, tick == last).tobytes()
            for _ in range(1 + pauses.get(tick, 0)):
                encoder.stdin.write(frame)
    if encoder.returncode:
        raise SystemExit(encoder.returncode)
    print(json.dumps(dict(seed=cards[0]["seed"], frames=last + sum(pauses.values()), pauses=pauses,
                          results=[card["last_visible_count"] for card in cards],
                          scores=[digest(args.pairs / role / "original/result.json") for role in SEARCH],
                          video=digest(args.output))))


if __name__ == "__main__":
    main()
