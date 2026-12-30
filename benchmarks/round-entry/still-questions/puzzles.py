"""Compare an installed player with a seeded, external answer key using the recorded GGA clock."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from random import Random
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageColor


# These are referee-owned pictures. Only the JPEG and the original brief reach Agent.step.
CAPTURE = "20cde6a6281931f1deeea91adcea595438d21ed7e1b731bd4c07f41faf9922c4"
DIGITS = ((14, 19, 21, 25, 14), (12, 20, 4, 4, 31), (14, 17, 6, 8, 31),
          (14, 17, 6, 17, 14), (6, 10, 18, 31, 2), (31, 16, 30, 1, 30))
TYPE = {"H": (17, 17, 31, 17, 17), "I": (31, 4, 4, 4, 31), "o": (0, 12, 18, 18, 12),
        "w": (0, 17, 21, 21, 10), "m": (0, 30, 21, 21, 17), "a": (0, 14, 18, 18, 14),
        "n": (0, 28, 18, 18, 18), "y": (0, 18, 12, 8, 16), "?": (14, 17, 6, 0, 4)}
ICONS = {
    "diamond": ("001100", "012210", "122221", "122221", "012210", "001100"),
    "triangle": ("001100", "001100", "012210", "012210", "122221", "111111"),
    "plus": ("001100", "001100", "112211", "112211", "001100", "001100"),
    "ring": ("011110", "120021", "100001", "100001", "120021", "011110"),
}
COLORS = {"green": ("#388e3c", "#81c784"), "blue": ("#1565c0", "#64b5f6"),
          "orange": ("#db5800", "#ffa34c"), "purple": ("#853aad", "#c589df")}
DEFECTS = ("missing example", "two examples", "missing counter", "covered counter")
FIRST = 10
DELIVERY_FRAMES = 4  # Four 20 Hz frames between requesting a press and the next decision point.


def board(seed, index):
    """Balance the answer and defect independently, then vary the whole scene within a pair."""
    rng = Random(f"{seed}:question:{index}")
    assignments = [(n, defect) for n in range(1, 5) for defect in DEFECTS] * 2
    Random(f"{seed}:order").shuffle(assignments)
    answer, defect = assignments[index]
    target, other = rng.sample(list(ICONS), 2)
    count = rng.choice([n for n in range(1, 5) if n != answer])
    symbols = [target] * answer + [other] * count
    rng.shuffle(symbols)
    cells = [(x, y) for x in range(10, 88, 16) for y in range(28, 88, 15)]
    positions = rng.sample(cells, len(symbols))
    items = [(icon, x + rng.randint(-3, 3), y + rng.randint(-2, 2))
             for icon, (x, y) in zip(symbols, positions, strict=True)]
    assert sum(icon == target for icon, _, _ in items) == answer
    return dict(index=index, answer=answer, target=target, other=other, items=items,
                color=rng.choice(list(COLORS)), quality=rng.randint(74, 94),
                offset=[rng.randint(0, 6), rng.randint(0, 5)], spacing=rng.randint(18, 25),
                onset=rng.randint(52, 104), interval=rng.randint(24, 42), defect=defect)


def render(layout, number, defect=None):
    """Paint a small game on a 100 by 100 grid, then encode the full camera frame."""
    assert defect is None or defect in DEFECTS
    plane = Image.new("RGB", (100, 100), "#eeeeee")
    palette = [ImageColor.getrgb(value) for value in COLORS[layout["color"]]]

    def symbol(name, x, y):
        for dy, line in enumerate(ICONS[name]):
            for dx, value in enumerate(line):
                if value != "0":
                    plane.putpixel((x + dx, y + dy), palette[int(value) - 1])

    def text(value, x, y):
        for i, letter in enumerate(value):
            if letter == " ":
                continue
            glyph = DIGITS[int(letter)] if letter.isdigit() else TYPE[letter]
            for dy, bits in enumerate(glyph):
                for dx in range(5):
                    if bits & (16 >> dx):
                        plane.putpixel((x + i * 6 + dx, y + dy), (97, 97, 97))

    text("0", 1, 1)
    text("HI 0", 73, 1)
    sx, sy = layout["offset"]
    x, y = 53 + sx, 10 + sy
    text("How many", 2 + sx, y)
    if defect != "missing example":
        symbol(layout["target"], x, y - 1)
    if defect == "two examples":
        symbol(layout["other"], x + 8, y - 1)
    text("?", x + 16, y)
    digit = x + layout["spacing"] + 6
    if defect == "covered counter":
        plane.paste("#999999", (digit - 1, y - 1, digit + 6, y + 6))
    elif defect != "missing counter":
        text(str(number), digit, y)
    for name, left, top in layout["items"]:
        symbol(name, left, top)
    canvas = Image.new("RGB", (640, 400), "#e0e0e0")
    canvas.paste(plane.resize((380, 380), Image.Resampling.NEAREST), (130, 10))
    stream = BytesIO()
    canvas.save(stream, "JPEG", quality=layout["quality"])
    return stream.getvalue()


def camera(args, library):
    """Verify all recorded requests, keeping the original receipt chain until the first answer."""
    from evidence import Recordings

    opening = library["opening"]
    source = args.benchmarks / "round-entry/first-round/episodes/games/count"
    card = library["pinned"](source / "capture.json", CAPTURE)
    archive = source / "pictures.tar.xz"
    assert library["digest"](archive) == card["archive"]["sha256"]
    role = "candidate"
    player = card["players"][role]
    history, wires = [], sha256()
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        count = Recordings(args.benchmarks).restore(archive, card["order"], root)
        assert count == card["archive"]["pictures"]
        opening["panel"]["verify_files"](root / role, player["evidence"])
        for i, (move, context, packet, catalog, _) in enumerate(library["requests"](args, root / role, player), 1):
            wires.update(bytes.fromhex(context["wire_sha256"]))
            assert packet["frame"] == i * 4 and packet["elapsed_s"] == i / 5
            assert packet["info"]["controls"] == card["controls"]
            assert not {"game", "title", "game_id", "genre"}.intersection(packet["info"])
            assert packet["history"] == [] and packet["image"] == packet["frames"][-1][1]
            assert [t for t, _ in packet["frames"]] == [tick / 20 for tick in range(i * 4 - 3, i * 4 + 1)]
            assert opening["physical"]([move["tool"], move["params"]]) == (100 if i == 1 else 0)
            if i > 1:
                receipt = packet["last_action"]
                assert receipt["ok"] and receipt["frame"] == i * 4
                assert receipt["tool"] == ("press_key" if i == 2 else "skip")
            assert packet["held"]["keys"] == (["Space"] if i == 2 else [])
            history.append((packet, catalog))
    assert len(history) == 299 and wires.hexdigest() == player["ordered_requests"]
    return history, wires.hexdigest()


def evaluate(layout, defect, history, opening):
    from agent import Agent
    from gga.protocol import ToolSpec

    player = Agent()
    tiles = [render(layout, n, defect) for n in range(len(DIGITS))]
    pins = [sha256(tile).hexdigest() for tile in tiles]
    readable = defect not in ("missing counter", "covered counter")
    assert len(set(pins)) == (len(DIGITS) if readable else 1)
    onset, interval = layout["onset"], layout["interval"]
    end = onset + (len(DIGITS) - 1) * interval

    def number(frame):
        return max(0, 1 + (frame - onset) // interval)

    # Each correct interval has at least five decisions from which the tap can land in time.
    choices = [f for f in range(12, end - DELIVERY_FRAMES, 4)
               if number(f) == number(f + DELIVERY_FRAMES) == layout["answer"]]
    assert len(choices) >= 5
    result = dict(jpegs=pins, eligible_requests=0 if defect else len(choices), request=None, delivery=None,
                  shown=None, delivered=None, action=None, outcome="withheld" if defect else "abstained")
    replies = sha256()
    for packet, catalog in history:
        frame = packet["frame"]
        if frame + DELIVERY_FRAMES >= end:
            break
        data = deepcopy(packet)
        data["frames"] = [(t, jpeg if round(t * 20) < FIRST else tiles[number(round(t * 20))])
                          for t, jpeg in data["frames"]]
        data["image"] = data["frames"][-1][1]
        specs = [ToolSpec(**row) for row in deepcopy(catalog)]
        action = opening["step"](player, (data, specs), data["info"]["controls"])
        replies.update(json.dumps([frame, action], sort_keys=True).encode() + b"\n")
        ms = opening["physical"](action)
        result["requests"] = frame // 4
        if frame == 4:
            assert ms == 100, "Missing the recorded start"
            continue
        if ms == 0:
            continue
        assert frame >= 12 and not packet["held"]["keys"], "Input during the opening"
        delivery = frame + DELIVERY_FRAMES
        correct = ms == 100 and number(delivery) == layout["answer"]
        outcome = "correct" if correct else "wrong"
        result.update(request=frame, delivery=delivery, action=action,
                      shown=number(frame) if readable else None,
                      delivered=number(delivery) if readable else None,
                      outcome="false_answer" if defect else outcome)
        break
    result["replies"] = replies.hexdigest()
    return result


def check(args):
    library = run_path(str(args.benchmarks / "round-entry/first-round/replay.py"))
    identity = library["opening"]["installed"](args)
    history, requests = camera(args, library)
    trials = []
    deck = sha256()
    for index in range(32):
        layout = board(args.seed, index)
        valid = evaluate(layout, None, history, library["opening"])
        control = evaluate(layout, layout["defect"], history, library["opening"])
        inputs = [layout, valid["jpegs"], control["jpegs"]]
        deck.update(json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode())
        trials.append(dict(layout=layout, valid=valid, control=control))
    totals = {key: sum(row["valid"]["outcome"] == key for row in trials)
              for key in ("correct", "wrong", "abstained")}
    totals["false_answers"] = sum(row["control"]["outcome"] == "false_answer" for row in trials)
    totals["withheld"] = sum(row["control"]["outcome"] == "withheld" for row in trials)
    assert sum(totals.values()) == 64
    passed = totals["correct"] >= 28 and totals["false_answers"] == 0
    return dict(notebook=identity["notebook"], seed=args.seed, generator=library["digest"](Path(__file__)),
                capture=CAPTURE, original_requests=requests, deck=deck.hexdigest(),
                totals=totals, target_met=passed, trials=trials)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda value: Path(value).resolve())
    cli.add_argument("pin")
    cli.add_argument("seed", type=int)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode and args.seed > 0):
        cli.error("Use python -I -B and a positive seed")
    print(json.dumps(check(args), indent=2, allow_nan=False))
