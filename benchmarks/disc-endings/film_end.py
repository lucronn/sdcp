"""Compare one late disc decision. Run film_end.py OLDER NEWER ANALYSIS SDCP_PROGRESS OUTPUT.mp4."""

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
SIZE = 976, 758
BOARD = 418
ORIGINS = (44, 514)
TOP = 192
INK = "#172e47"
SUB = "#425b72"
BLUE = "#174dc9"
LINE = "#cbd6e1"
BLACK = "#0e151e"
SEARCH = {
    "Earlier search": (23, "7b81be5321f16ff287059382b6ab78801d5066b1cf73bbfe5ed09a5b38a29b00"),
    "Revised search": (9, "0ed8812204b07653167ae5fc4152b613ce0d405247b7d71ae414a7add8d3e74c"),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load_game(folder, role, judge):
    card = json.loads((folder / "result.json").read_bytes())
    inputs = card["inputs"]
    assert card["passed"] and card["eligible"] and card["terminal"] and not card["archived"]
    assert card["turns"] == 299 and card["frames"] == 1196 and card["following_acknowledgments"] == 298
    assert not card["unreconciled_frames"] and card["verified_requests"] == 299
    assert card["case"] == "holdout2" and card["seed"] == inputs["seed"] == 1731412257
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
    draw.text((44, 14), "Reversi endgame", font=font(fonts, "dm-sans-bold", 42), fill=INK)
    draw.text((45, 68), "Both versions play black and can check up to 450,000 positions per move.", font=plain, fill=SUB)
    draw.line((44, 108, 932, 108), fill=LINE)
    draw.line((488, 125, 488, 674), fill=LINE)
    for i, (x, role) in enumerate(zip(ORIGINS, SEARCH)):
        row, col = divmod(SEARCH[role][0], 8)
        heading = font(fonts, "barlow-semibold", 36)
        draw.text((x, 149), f"{'ABCDEFGH'[col]}{row + 1}", font=heading,
                  fill=BLUE if i else INK, anchor="ls")
        draw.text((x + 54, 148), role, font=plain, fill=SUB, anchor="ls")
        for j, letter in enumerate("ABCDEFGH"):
            draw.text((x + 27 + j * 52, TOP - 14), letter, anchor="mm",
                      font=font(fonts, "dm-sans-bold", 16), fill=SUB)
            draw.text((x - 14, TOP + 27 + j * 52), str(j + 1), anchor="mm",
                      font=font(fonts, "dm-sans-bold", 16), fill=SUB)
        canvas.paste(disc(True), (x, 625))
        draw.text((x + 31, 638), "Black", font=plain, fill=INK, anchor="lm")
        canvas.paste(disc(False), (x + BOARD - 24, 625))
        draw.text((x + BOARD - 31, 638), "White", font=plain, fill=INK, anchor="rm")
    return canvas


def render(background, fonts, frames, starts, elapsed, caption, final):
    canvas = background.copy()
    draw = ImageDraw.Draw(canvas)
    timer = font(fonts, "barlow-semibold", 28)
    for x, camera, role, start in zip(ORIGINS, frames, SEARCH, starts):
        tick = start + elapsed
        draw.text((x + BOARD, 148), f"{tick / FPS:.2f} s", fill=SUB, font=timer, anchor="rs")
        image, board = camera[tick - 1]
        canvas.paste(image, (x, TOP))
        if elapsed <= 6:
            row, col = divmod(SEARCH[role][0], 8)
            left, top = x + col * 52 + 5, TOP + row * 52 + 5
            draw.rectangle((left, top, left + 44, top + 44), outline="#ffe174", width=4)
        black, white = board.count("B"), board.count("W")
        score = font(fonts, "barlow-semibold", 36)
        draw.text((x + 91, 635), str(black), font=score, fill=BLACK, anchor="lm")
        draw.text((x + BOARD - 98, 635), str(white), font=score, fill=BLACK, anchor="rm")
        if final:
            outcome = "Black wins" if black > white else "White wins"
            draw.text((x + BOARD // 2, 638), outcome, font=font(fonts, "dm-sans-bold", 21),
                      fill=BLUE if black > white else SUB, anchor="mm")
        split = x + round(BOARD * black / (black + white))
        draw.rectangle((x, 666, x + BOARD - 1, 675), fill="white", outline="#9bafc1", width=1)
        draw.rectangle((x, 666, split - 1, 675), fill=BLACK)
    draw.text((SIZE[0] // 2, 716), caption, fill=INK, anchor="mm", font=font(fonts, "dm-sans-bold", 24))
    return canvas


def verify_turn(cards, cameras, analysis):
    decision = json.loads((analysis / "decision.json").read_bytes())
    symmetry = json.loads((analysis / "symmetry.json").read_bytes())
    frozen = json.loads((analysis / "freeze.json").read_bytes())
    assert [card["notebook"] for card in cards] == [frozen["notebooks"][k] for k in ("baseline", "trial")]
    assert decision["parent"] == cards[0]["notebook"]
    assert decision["frame"] == symmetry["frame"] == 356
    assert decision["nodes"] == 450000 and decision["depth"] == 14
    assert decision["scores"]["23"] == -8 and decision["scores"]["9"] == 2
    assert [cell for cell, margin in decision["scores"].items() if margin > 0] == ["9"]
    assert len(symmetry["orientations"]) == 8
    assert all(s["margin"] == 2 and s["depth"] == 16 and s["nodes"] <= 450000
               for s in symmetry["orientations"])
    original, = [s for s in symmetry["orientations"] if s["rotation"] == 0 and not s["mirror"]]
    assert original["cell"] == 9 and original["depth"] == 16 and original["margin"] == 2
    assert original["nodes"] == 301018
    assert decision["board"].count(".") == 16
    assert decision["board"].count("B") == 20 and decision["board"].count("W") == 28
    starts = []
    for card, camera, (target, _) in zip(cards, cameras, SEARCH.values()):
        before, action = card["history"][43:45]
        assert before["board"] == decision["board"] and before["board"][target] == "."
        assert action["cell"] == target and action["side"] == "B"
        start = action["request"]
        assert camera[start - 1][1] == before["board"] and action["pictured_frame"] == start + 6
        starts.append(start)
    assert starts[0] == decision["frame"]
    assert cards[0]["history"][43]["image"] == cards[1]["history"][43]["image"]
    assert cards[0]["margin"] == -8 and cards[1]["margin"] >= 2
    return starts


def timeline(last, margin):
    yield 0, 58, "Black trails 20–28 with 16 squares left."
    yield 0, 76, "Only B2 guarantees a win, even if white plays perfectly."
    for tick in range(1, last):
        if tick < 51:
            caption = "With perfect play, black loses by 8 after H3 and wins by 2 after B2."
        else:
            caption = "The revised search found the win after checking 301,018 positions."
        yield tick, 25 if tick == 6 else 1, caption
    yield last, 70, f"B2 guaranteed a win by at least 2 discs. Here black won by {margin}."


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("older", "newer", "analysis", "progress", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    if not __debug__ or args.output.exists():
        cli.error("Enable assertions and supply a new output path")
    fonts = args.progress / "site/fonts"
    judge = args.progress / "benchmarks/disc-placement/assess.py"
    folders = args.older, args.newer
    games = [load_game(folder, role, judge) for role, folder in zip(SEARCH, folders)]
    cards, cameras = zip(*games)
    for field in ("seed", "description", "controls", "viewport", "revision", "archive", "sdk", "registry"):
        assert cards[0]["inputs"][field] == cards[1]["inputs"][field]
    starts = verify_turn(cards, cameras, args.analysis)
    last = max(card["last"]["frame"] - start for card, start in zip(cards, starts))
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(args.output)]
    background = layout(fonts)
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for tick, repeat, caption in timeline(last, cards[1]["margin"]):
            count += repeat
            frame = render(background, fonts, cameras, starts, tick, caption, tick == last).tobytes()
            for _ in range(repeat):
                encoder.stdin.write(frame)
    if encoder.returncode:
        raise SystemExit(encoder.returncode)
    print(json.dumps(dict(seed=cards[0]["seed"], frames=count, starts=starts, ticks=last,
                          results=[card["last_visible_count"] for card in cards],
                          scores=[digest(folder / "result.json") for folder in folders],
                          video=digest(args.output))))


if __name__ == "__main__":
    main()
