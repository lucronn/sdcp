"""Check three retained boards up to the first changed action and replay all five controls."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


PREVIOUS = "bed9a730652664cfd94cfa0d3017e6304c6cbab6798b720f5164b2f1d1f10a19"
STUDY = "52206a1a1d0ba5dd537f501634ffa13d625932d43cbed22637115bdffa0b1818"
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
    recovery = None
    assert len(rows) == 299
    for turn, packet, tools in rows:
        if target and not baseline:
            before = deepcopy(player)
            timing = before.unfamiliar.timing
            transform = timing.turn if timing is not None else None
            if transform is not None and recovery is None:
                picture = packet["image"]
                board = RingBoard.read(picture, turn=transform)
                ordinary = RingBoard.read(picture)
                if board is not None and (ordinary is None or ordinary.grid(transform.center) is None):
                    cells = board.grid(transform.center)
                    kind = "sparse" if cells else "junction"
                    cells = cells or transform.junction(board)
                    if cells and transform.choose(board) is not None:
                        recovery = dict(frame=packet["frame"], jpeg=sha256(picture).hexdigest(),
                                        transform=transform._asdict(), kind=kind, pieces=len(cells),
                                        incoming=board.incoming, turns=transform.choose(board))
        action = step(player, (packet, tools), packet["info"]["controls"])
        if action == turn["action"]:
            matched += 1
            continue
        assert target and not baseline
        first = dict(frame=packet["frame"], previous=turn["action"], current=action,
                     jpeg=sha256(packet["image"]).hexdigest(), guards=guards(step, before, packet, tools))
        # The reference player's later receipts belong to a different trajectory.
        break
    return dict(requests=len(rows), matched_prefix=matched, recovery=recovery, first=first)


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
    games = {}
    for name in summary["games"]:
        if name != "forfour":
            rows = cameras.rows(root, name, summary, control)
            games[name] = compare(cameras.opening.step, rows, False, args.pin == control)
    root = rounds / "guide-mark"
    study = read(root / "outcome.json", STUDY)
    assert study["notebook"] == control
    boards = {}
    for draw in ("fresh1", "fresh3", "fresh4"):
        summary = read(root / draw / "summary.json", study["pairs"][draw]["summary"])
        match = summary["games"]["forfour"]["comparison"]
        assert match["first_difference"] is None and match["matched_pictures"] == 1196
        assert summary["players"]["parent"] == control
        rows = cameras.rows(root / draw, "forfour", summary, summary["players"]["candidate"])
        boards[draw] = compare(cameras.opening.step, rows, True, args.pin == control)
    return dict(player=args.pin, previous=PREVIOUS, study=STUDY, games=games, boards=boards)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    parser.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    print(json.dumps(check(parser.parse_args()), indent=2, allow_nan=False))
