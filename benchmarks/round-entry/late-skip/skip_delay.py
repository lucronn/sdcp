"""Replay a single delayed skip on fully matched R40 histories.

The captured control program runs unchanged until the next press. Place the
reply at the new grid point using the organizer's receipt and history code.
Stop on the first action mismatch or the next press, whichever comes first.
"""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


DELAYS_MS = (10, 199, 200, 251, 399, 400, 600)


def recorded_games(args, replay, summary, freeze):
    from evidence import Recordings

    results = replay["read"](replay["HERE"] / "replay-candidate.json")
    assert results["notebook"] == summary["players"]["candidate"]
    for name, directory, card, role, _ in replay["sessions"](summary, freeze, "candidate", True):
        previous = results["games"][name]
        if previous["first_difference_from_recorded_frame"] is not None:
            continue
        archive = directory / "pictures.tar.xz"
        assert replay["digest"](archive) == card["archive"]["sha256"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            picture_count = Recordings(args.benchmarks).restore(archive, card["order"], root)
            assert picture_count == card["archive"]["pictures"]
            camera = root / role
            recorded = card["players"][role]
            replay["library"]["opening"]["panel"]["verify_files"](camera, recorded["evidence"])
            wires = sha256()
            timeline = {}
            for row, context, packet, tools, _ in replay["library"]["requests"](args, camera, recorded):
                wires.update(bytes.fromhex(context["wire_sha256"]))
                assert packet["frame"] == (len(timeline) + 1) * 4 and not packet["history"]
                timeline[packet["frame"]] = packet, tools, (row["tool"], row["params"])
            assert wires.hexdigest() == recorded["ordered_requests"] == previous["inputs"]
        yield name, timeline


def delivery(start, delay):
    from gga.game import counted_frame, effect_point

    # Handout at the recorded grid, with one new rendered frame before receipt.
    run = start + 1
    counted = counted_frame(run, start, delay / 1000, 20)
    frame = 4 * effect_point(counted, start // 4, 4)
    return run, counted, frame


def first_window(source, delay):
    presses = [tick for tick, (_, _, reply) in source.items() if reply[0] == "press_key"]
    for previous, following in zip(presses, presses[1:]):
        start = previous + 4
        if delivery(start, delay)[2] <= following:
            assert all(source[f][2] == ("skip", {}) for f in range(start, following, 4))
            return start, following


def compare(replay, source, start, following, delay):
    from action_receipt import applied
    from agent import Agent
    from gga.game import pick_history

    run, counted, at = delivery(start, delay)
    assert at <= following and source[start][2] == ("skip", {})
    history = []
    for tick in range(start + 4, at, 4):
        packet, _, action = source[tick]
        assert action == ("skip", {})
        history.extend((round(t * 20), t, picture) for t, picture in packet["frames"])
    kept = pick_history(history, start + 1, at - 4)
    player = Agent()
    first_difference = None
    for tick in range(4, following + 1, 4):
        if start < tick < at:
            continue
        packet, tools, expected = source[tick]
        if tick == at:
            packet = deepcopy(packet)
            receipt = packet["last_action"]
            assert receipt["tool"] == "skip"
            receipt.update(received_frame=counted, run_frame=run, wall_latency_s=delay / 1000)
            assert applied(receipt, "skip", start, at)
            packet["history"] = [(t, picture) for _, t, picture in kept]
        action = replay["play"](player, packet, tools)
        if action != expected:
            first_difference = dict(frame=tick, expected=expected, actual=action)
            break
    return dict(request=start, delivery=at, history=len(kept), next_press=following,
                first_difference=first_difference)


def main(args):
    replay = run_path(str(args.benchmarks / "round-entry/still-questions/replay.py"))
    summary = replay["read"](replay["HERE"] / "episodes/summary.json")
    registration = replay["pinned"](replay["HERE"] / "registration.json", summary["registration"])
    freeze = replay["pinned"](replay["HERE"] / "freeze.json", registration["freeze"])
    replay["library"]["opening"]["installed"](args)
    games = {}
    for name, source in recorded_games(args, replay, summary, freeze):
        rows = {}
        for delay in DELAYS_MS:
            # Use the same paired interval for the delays either side of 200 ms.
            interval = first_window(source, max(200, delay))
            if interval:
                rows[delay] = compare(replay, source, *interval, delay)
        games[name] = rows
    totals = {}
    for delay in DELAYS_MS:
        cases = [rows[delay] for rows in games.values() if delay in rows]
        matches = sum(row["first_difference"] is None for row in cases)
        totals[delay] = dict(cases=len(cases), matches=matches)
    return dict(notebook=args.pin, totals=totals, games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda value: Path(value).resolve())
    cli.add_argument("pin")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(main(args), indent=2))
