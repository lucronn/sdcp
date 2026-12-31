"""Check the original board up to the first changed action and replay all five controls."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


PREVIOUS = "bed9a730652664cfd94cfa0d3017e6304c6cbab6798b720f5164b2f1d1f10a19"
CAMERAS = "5c5ffd5689e26ec63fb4d69e73e9e31de261c9a8d68784d5843c52de5bf1bc7a"


def guards(step, before, packet, tools):
    receipt = packet["last_action"]
    active = dict(keys=["Space"], buttons=[], start_frame=packet["frame"], end_frame=packet["frame"] + 4)
    trials = {
        "missing_picture": dict(frames=packet["frames"][1:]),
        "refused": dict(last_action=dict(receipt, ok=False, refused=True)),
        "missing_receipt": dict(last_action={}),
        "held": dict(held=dict(packet["held"], keys=["Space"])),
        "busy": dict(program=[active], program_left_s=.2),
        "missing_tool": {},
    }
    answers = {}
    for name, changes in trials.items():
        catalog = [t for t in tools if t.name != "press_key"] if name == "missing_tool" else tools
        action = step(deepcopy(before), (packet, catalog), packet["info"]["controls"], **changes)
        assert action == ["skip", {}], (name, action)
        answers[name] = action
    return answers


def compare(step, rows, target, baseline):
    from agent import Agent, RingBoard

    player = Agent()
    first = None
    matched = 0
    tap_frames = []
    for turn, packet, tools in rows:
        frame = packet["frame"]
        if turn["action"][0] == "press_key":
            tap_frames.append(frame)
        if first is not None:
            # Later packets still contain the reference player's receipts.
            continue
        if target and not baseline:
            before = deepcopy(player)
        action = step(player, (packet, tools), packet["info"]["controls"])
        if action == turn["action"]:
            matched += 1
            continue
        assert target and not baseline
        transform = before.unfamiliar.timing.turn
        picture = packet["image"]
        assert transform is not None and RingBoard.read(picture) is None
        board = RingBoard.read(picture, tracking=True)
        turns = transform.choose(board)
        assert turns and action == ["press_key", dict(key="Space", hold_ms=100)]
        first = dict(frame=frame, previous=turn["action"], current=action,
                     jpeg=sha256(picture).hexdigest(), transform=transform._asdict(),
                     incoming=board.incoming, pitch=board.pitch, axis=board.axis,
                     pieces=len(board.pieces), turns=turns, guards=guards(step, before, packet, tools))
    assert len(rows) == 299
    if target:
        assert len(tap_frames) == 121 and tap_frames[-117:] == list(range(264, 1193, 8))
        assert baseline or first is not None
    return dict(requests=len(rows), reference_presses=len(tap_frames), matched_prefix=matched, first=first)


def check(args):
    rounds = args.benchmarks / "round-entry"
    helper = rounds / "visible-turns/replay.py"
    assert sha256(helper.read_bytes()).hexdigest() == CAMERAS
    cameras = run_path(str(helper))["Cameras"](args)
    read = cameras.live.read
    root = rounds / "opening-player"
    previous = read(root / "outcome.json", PREVIOUS)
    summary = read(root / "summary.json", previous["summary"])
    control = previous["notebook"]
    assert summary["players"]["candidate"] == control
    assert summary["games"]["forfour"]["live"]["candidate"]["points"]["60"] == 0
    games = {}
    for name in summary["games"]:
        rows = cameras.rows(root, name, summary, control)
        games[name] = compare(cameras.opening.step, rows, name == "forfour", args.pin == control)
    return dict(player=args.pin, previous=PREVIOUS, games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    parser.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    print(json.dumps(check(parser.parse_args()), indent=2, allow_nan=False))
