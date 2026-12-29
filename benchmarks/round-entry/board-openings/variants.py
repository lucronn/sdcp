"""Vary the board, moving strip, time limit and results while keeping the original SDK interface."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from math import cos, radians, sin
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from checks import actions, encode, still
from probe import ENTER, WAIT, exposure, opening, picture


COUNT = 24
DARK = (15, 21, 34)
PLATES = [(65, 110, 198), (36, 154, 125), (162, 92, 165), (178, 119, 60)]
FINISHES = ("a win", "a draw", "a win or draw", "a win or a loss", "a loss or a draw")
CLOCKS = ("", " until the clock expires", " until time runs out", " until the 30 seconds run out")


def column_case(packets, rng):
    trial = deepcopy(packets[:3])
    pitch = rng.randint(36, 51)
    left = rng.randint(20, 620 - 7 * pitch)
    top = rng.randint(68, 386 - 6 * pitch)
    radius = rng.randint(round(.37 * pitch), round(.42 * pitch))
    plate = rng.choice(PLATES)
    quality = rng.choice([78, 85, 92, 96])
    subject = rng.choice(["Another board", "A fresh game", "The next round", "A new board"])
    verb = rng.choice(["opens", "appears", "begins", "starts"])
    after = "after " + rng.choice(FINISHES)
    if rng.randrange(2):
        rule = f"{subject} {verb} {after}"
    else:
        rule = f"{after.capitalize()}, {subject.lower()} {verb}"
    rule += rng.choice(CLOCKS) + "."
    for obs, _, _ in trial:
        obs.info["description"] = obs.info["description"].rsplit(". ", 1)[0] + ". " + rule

    # Use a fresh high-resolution drawing so the rims cross JPEG blocks
    # differently from the original game.
    board = Image.new("RGB", (1280, 800), DARK)
    draw = ImageDraw.Draw(board)
    draw.rectangle((2 * left - 8, 2 * top - 8, 2 * (left + 7*pitch) + 8, 2 * (top + 6*pitch) + 8), fill=plate)
    for row in range(6):
        for column in range(7):
            x = 2 * left + (2 * column + 1) * pitch
            y = 2 * top + (2 * row + 1) * pitch
            r = 2 * radius
            draw.ellipse((x-r, y-r, x+r, y+r), fill=(9, 15, 30), outline=(215, 222, 236), width=2)
    blank = board.resize((640, 400), Image.Resampling.LANCZOS)
    still(trial[2][0], encode(blank, quality))

    conditions = deepcopy(trial[:1])
    conditions[0][0].info["controls"] += " Wait for the signal before starting."
    falling = deepcopy(trial)
    airborne = blank.copy()
    x = round(left + (rng.randrange(7) + .5) * pitch)
    y = top + 2 * pitch
    ImageDraw.Draw(airborne).ellipse((x-radius, y-radius, x+radius, y+radius), fill="orange")
    time = falling[2][0].frames[1][0]
    falling[2][0].frames[1] = (time, encode(airborne, quality))
    blocked = deepcopy(trial)
    printed = picture(packets[0][0].image).crop((166, 250, 474, 302))
    blank.paste(printed, (166, 4))
    still(blocked[2][0], encode(blank, quality))
    controls = dict(wait=conditions, falling=falling, key=blocked)
    return trial, controls, dict(start=[left, top], pitch=pitch, quality=quality, rule=rule)


def field_case(packets, rng):
    trial = deepcopy(packets[:4])
    pitch = rng.randint(29, 39)
    rows, cols = rng.randint(6, 8), rng.randint(8, 10)
    offset = rng.randint(12, 33)
    right = bool(rng.randrange(2))
    left = 640 - cols * pitch - offset if right else offset
    top = rng.randint(32, 380 - rows * pitch)
    center = rng.randint(98, 116) if right else rng.randint(524, 542)
    height = rng.randint(122, 169)
    caption = rng.randint(301, 329)
    amplitude = rng.randint(26, 43)
    phase = rng.randrange(360)
    spin = rng.choice([-14, -10, 8, 11])
    tint = rng.choice([(12, 50, 56), (52, 39, 20), (32, 21, 52)])
    quality = rng.choice([81, 86, 93, 97])
    labels = [picture(packets[i][0].image).crop((20, 322, 192, 368)) for i in (0, 2)]

    def render(active, tick, retain=False):
        image = Image.new("RGB", (640, 400), DARK)
        draw = ImageDraw.Draw(image)
        def shade(n):
            return tuple(min(255, c + n) for c in tint)
        value = 119 if active else 54
        for row in range(rows):
            for col in range(cols):
                x, y = left + pitch * col, top + pitch * row
                draw.rectangle((x+1, y+1, x+pitch-2, y+pitch-2), fill=shade(value))
                draw.rectangle((x+1, y+1, x+pitch-2, y+2), fill=shade(value+55))
                draw.rectangle((x+1, y+pitch-3, x+pitch-2, y+pitch-2), fill=shade(value-40))
        image.paste(labels[int(active and not retain)], (center - 86, caption))
        angle = radians(phase + spin * tick)
        end = center + round(cos(angle) * amplitude), height + round(sin(angle) * amplitude)
        draw.ellipse((center-amplitude, height-amplitude, center+amplitude, height+amplitude),
                     outline=(74, 113, 140), width=2)
        draw.line((center, height, *end), fill=(51, 255, 205), width=3)
        return image

    title = encode(render(False, 0), quality)
    blocked = deepcopy(trial)
    for stream in (trial, blocked):
        for obs, _, _ in stream[:2]:
            still(obs, title)
        for turn in (2, 3):
            ready = stream[turn][0]
            ready.frames = [(time, encode(render(True, round(time * 20), stream is blocked), quality))
                            for time, _ in ready.frames]
            ready.image = ready.frames[-1][1]
    intrusion = deepcopy(trial)
    altered = rng.choice((2, 3))
    packet = intrusion[altered][0]
    tick = rng.randrange(3)
    time = packet.frames[tick][0]
    image = render(True, round(time * 20))
    x = left + rng.randrange(cols) * pitch + pitch // 2
    y = top + rng.randrange(rows) * pitch + pitch // 2
    ImageDraw.Draw(image).rectangle((x-5, y-5, x+5, y+5), fill=(255, 180, 60))
    packet.frames[tick] = (time, encode(image, quality))
    refused = deepcopy(trial)
    refused[1][0].last_action["ok"] = False
    controls = dict(board=intrusion, missing_delivery=refused, key=blocked)
    return trial, controls, dict(start=[left, top], pitch=pitch, count=[cols, rows], quality=quality,
                                 rotation=spin, center=[center, height], affected=round(time * 20))


def target(game, params, result):
    expected = [ENTER, WAIT] if game == "columns" else [ENTER, WAIT, WAIT]
    if result[:-1] != expected or result[-1][0] != "click":
        return False
    point = result[-1][1]
    left, top = params["start"]
    pitch = params["pitch"]
    row = 5 if game == "columns" else 0
    columns = range(7) if game == "columns" else [0]
    return (abs(point["y"] - (top + (row + .5) * pitch)) <= .3 * pitch
            and any(abs(point["x"] - (left + (col + .5) * pitch)) <= .3 * pitch for col in columns))


def measure(game, trial, controls, params):
    variants = {"positive": trial, **controls}
    fingerprints = {name: exposure(stream) for name, stream in variants.items()}
    digest = sha256(json.dumps(fingerprints, sort_keys=True).encode()).hexdigest()
    results = actions(trial)
    adverse = {}
    for label, stream in controls.items():
        replies = actions(stream)
        moves = [(i, a) for i, a in enumerate(replies) if a != WAIT and not (i == 0 and a == ENTER and label != "wait")]
        if moves:
            adverse[label] = moves
    return dict(parameters=params, images=digest, actions=results, correct=target(game, params, results),
                controls=sorted(controls), false_inputs=adverse)


def run(args):
    cases = {}
    rng = Random(args.seed)
    for group, game, create in (("followup", "columns", column_case), ("crossed", "field", field_case)):
        original = opening(args.benchmarks, group, game, override="trial")
        rows = []
        for _ in range(COUNT):
            trial, controls, params = create(original, rng)
            rows.append(measure(game, trial, controls, params))
        cases[game] = rows
    pins = {p: sha256((args.modules / p).read_bytes()).hexdigest() for p in ("agent.py", "column_game.py")}
    return dict(modules=pins, seed=args.seed, cases=cases)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "benchmarks"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    parser.add_argument("seed", type=int)
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit), str(args.benchmarks / "round-entry/tour")]
    print(json.dumps(run(args), indent=2))
