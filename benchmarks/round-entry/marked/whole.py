"""Independently follow a whole Tide Stones match on the organizer camera."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from runpy import run_path

from PIL import Image


# Calibrated on the original 640 x 400 pictures. Used only by the external judge.
LEFT, TOP, PITCH = 264, 56, 40
COLORS = {"B": (40, 51, 64), "W": (253, 250, 237), ".": (58, 135, 124)}
START = "." * 27 + "WB" + "." * 6 + "BW" + "." * 27


def face(pixel):
    candidates = [piece for piece, rgb in COLORS.items()
                  if max(abs(a - b) for a, b in zip(pixel, rgb)) <= 45]
    if len(candidates) != 1:
        raise ValueError(f"Unreadable disc sample {pixel}")
    return candidates[0]


def board(jpeg):
    with Image.open(BytesIO(jpeg)) as image:
        assert image.size == (640, 400) and image.format == "JPEG"
        pixels = image.convert("RGB").load()
        position = []
        for i in range(64):
            row, col = divmod(i, 8)
            x = LEFT + col * PITCH + PITCH // 2
            y = TOP + row * PITCH + PITCH // 2
            # Sample full-size pixels midway between the dot and the rim.
            labels = {face(pixels[x + dx, y + dy]) for dx, dy in
                      ((0, 10), (10, 0), (0, -10), (-10, 0), (8, 8), (-8, 8), (8, -8), (-8, -8))}
            if len(labels) != 1:
                raise ValueError(f"Conflicting samples in cell {i}")
            position.append(labels.pop())
    return "".join(position)


def square(point):
    col, dx = divmod(point["x"] - LEFT, PITCH)
    row, dy = divmod(point["y"] - TOP, PITCH)
    assert 0 <= row < 8 and 0 <= col < 8
    assert max(abs(dx - PITCH // 2), abs(dy - PITCH // 2)) <= 6
    return row * 8 + col


def name(index):
    row, col = divmod(index, 8)
    return "abcdefgh"[col] + str(row + 1)


def opposite(side):
    return "W" if side == "B" else "B"


def timeline(folder, card):
    for filename, pin in card["evidence"].items():
        assert sha256((folder / filename).read_bytes()).hexdigest() == pin
    pictures = json.loads((folder / "pictures.json").read_bytes())
    actions = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    assert len(actions) == len(pictures) == card["steps"]

    @lru_cache(None)
    def read(pin):
        jpeg = (folder / "pictures" / (pin + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == pin
        return board(jpeg)

    history = []
    clicks = []
    for i, (packet, action) in enumerate(zip(pictures, actions, strict=True)):
        tick = (i + 1) * 4
        assert tick == packet["frame"] == action["frame"]
        assert action["image_sha256"] == packet["image"] == packet["recent"][-1][1]
        for frame, (time, pin) in zip(range(tick - 3, tick + 1), packet["recent"], strict=True):
            assert time == frame / 20
            position = read(pin)
            if not history or position != history[-1]["position"]:
                history.append(dict(frame=frame, position=position, jpeg=pin))
        if action["tool"] == "click":
            point = action["params"]
            assert point.get("button", "left") == "left"
            item = dict(request=tick, square=square(point), point=point)
            if i + 1 < len(actions):
                ack = actions[i + 1]["previous"]
                assert ack["ok"] and ack["tool"] == "click" and ack["frame"] == tick + 4
                assert tick < ack["run_frame"] <= ack["received_frame"] <= ack["frame"]
                assert not any(ack.get(k) for k in ("error", "dropped", "replaced", "refused"))
                assert pictures[i + 1]["held"]["pointer"] == [point["x"], point["y"]]
                item["receipt"] = tick + 4
            clicks.append(item)
        elif i == 0:
            assert action["tool"] == "press_key" and action["params"]["key"] == "Space"
        else:
            assert action["tool"] == "skip"
    return history, clicks


def judge(folder, card, moves):
    history, requests = timeline(folder, card)
    assert history[0]["position"] == START
    side = "B"
    played = []
    passes = []
    for before, after in zip(history, history[1:]):
        position = before["position"]
        choices = moves(position, side)
        if not choices:
            passes.append(dict(frame=before["frame"], side=side))
            side = opposite(side)
            choices = moves(position, side)
        target, = [i for i, result in choices.items() if result == after["position"]]
        after.update(side=side, square=name(target), choices=len(choices))
        if side == "B":
            receipt = requests[len(played)]
            assert before["frame"] <= receipt["request"] < receipt["receipt"] <= after["frame"]
            assert target == receipt["square"]
            after.update(request=receipt["request"], receipt=receipt["receipt"])
            played.append((after["request"], after["frame"]))
        side = opposite(side)
    assert played[:8] == [(event["request"], event["frame"]) for event in card["events"]]
    assert card["score"] == min(len(played), 8)
    last = history[-1]
    position = last["position"]
    legal = {who: [name(i) for i in moves(position, who)] for who in "BW"}
    terminal = not legal["B"] and not legal["W"]
    if not terminal and not legal[side]:
        passes.append(dict(frame=last["frame"], side=side))
        side = opposite(side)
    pending = requests[len(played):]
    if pending:
        request, = pending
        assert side == "B" and last["frame"] <= request["request"]
        assert request["request"] >= card["steps"] * 4 - 4
        assert name(request["square"]) in legal["B"]
    black, white = position.count("B"), position.count("W")
    winner = None
    if terminal:
        winner = "B" if black > white else "W" if white > black else "draw"
    assert 4 + len(history) - 1 == black + white
    return dict(black=black, white=white, placements=len(played), moves=len(history) - 1,
                legal=legal, last_change=last["frame"], passes=passes, pending=pending,
                terminal=terminal, winner=winner, history=history)


def assess(lab, benchmarks, game):
    # The existing referee walks rows and columns. It never imports the player.
    moves = run_path(str(benchmarks / "disc-placement/assess.py"))["moves"]
    return {role: judge(lab / "pairs" / ("discs-" + role), game["players"][role], moves)
            for role in ("reference", "trial")}
