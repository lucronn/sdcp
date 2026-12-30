"""Replay two consecutive slow skips. Compare every later decision while the actions match."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
SINGLE = "284257df020f51c8e4f1ca77f4038ddd0a7d2630021333ab2ecd328874f48b81"
SUMMARY = "577ca5a83742e61627b0e464d68d23796d213b4e5abd1018c12b673763192797"
REPLAY = "c54fb01456fe07c6105a2d57118a6049b1be364e91d9f9b57c90cabb514f6317"
SCHEDULES = ((200, 200), (200, 400))
SKIP = ("skip", {})


def eligible(source, delays, delivery):
    """Use only recorded actions and actual key state to choose intervals."""
    presses = [tick for tick, (_, _, move) in source.items() if move[0] == "press_key"]
    for previous, following in zip(presses, presses[1:]):
        start = previous + 4
        middle = delivery(start, delays[0])[2]
        end = delivery(middle, delays[1])[2]
        if end > following:
            continue
        assert all(source[f][2] == SKIP for f in range(start, following, 4))
        active = all(source[f][0]["held"]["keys"] == ["Space"] for f in (middle, end))
        yield dict(request=start, middle=middle, delivery=end, next_press=following,
                   active_through_both=active)


def gap(source, start, end, delay, delivery):
    """An accepted skip leaves the running program and every physical input untouched."""
    from action_receipt import applied
    from gga.game import pick_history

    run, counted, at = delivery(start, delay)
    assert at == end == 4 * (counted // 4 + 1)
    assert source[start][2] == SKIP
    missing = []
    for tick in range(start + 4, end, 4):
        fields, _, move = source[tick]
        assert move == SKIP
        missing.extend((round(t * 20), t, jpeg) for t, jpeg in fields["frames"])
    kept = pick_history(missing, start + 1, end - 4)
    assert [f for f, _, _ in kept] == list(range(start + 1, end - 3))
    packet = deepcopy(source[end][0])
    receipt = packet["last_action"]
    assert applied(receipt, "skip", end - 4, end) and not receipt.get("refused")
    receipt.update(received_frame=counted, run_frame=run, wall_latency_s=delay / 1000)
    assert applied(receipt, "skip", start, end)
    packet["history"] = [(t, jpeg) for _, t, jpeg in kept]
    return packet


def compare(replay, delivery, source, case, delays):
    from agent import Agent

    start, middle, end = case["request"], case["middle"], case["delivery"]
    following = case["next_press"]
    adjusted = {middle: gap(source, start, middle, delays[0], delivery),
                end: gap(source, middle, end, delays[1], delivery)}
    press = source[start - 4][2]
    assert press[0] == "press_key" and press[1]["key"] == "Space"
    hold_ms = press[1].get("hold_ms", 100)
    release = start + hold_ms // 50
    assert hold_ms % 50 == 0 and release <= following
    for f in range(start, following + 1, 4):
        obs = source[f][0]
        assert obs["held"]["keys"] == (["Space"] if f < release else [])
        assert obs["program_left_s"] == max(0, release - f) / 20

    player = Agent()
    matched = 0
    last_match = None
    first_difference = None
    matched_actions = sha256()
    for tick, (original, tools, expected) in source.items():
        if start < tick < end and tick != middle:
            continue
        action = replay["play"](player, adjusted.get(tick, original), tools)
        if action != expected:
            first_difference = dict(frame=tick, expected=expected, actual=action)
            break
        matched += 1
        last_match = tick
        matched_actions.update(json.dumps([tick, action], sort_keys=True).encode() + b"\n")

    omitted = (end - start) // 4 - 2
    assert first_difference or matched == len(source) - omitted
    return dict(**case, delays_ms=delays, release=release, hold_ms=hold_ms,
                history=[len(packet["history"]) for packet in adjusted.values()],
                omitted_skips=omitted, next_action=source[following][2],
                matched=matched, last_match=last_match, matched_actions=matched_actions.hexdigest(),
                matched_next_press=last_match is not None and last_match >= following,
                first_difference=first_difference)


def totals(rows):
    next_press = sum(row["matched_next_press"] for row in rows)
    completed = sum(row["first_difference"] is None for row in rows)
    return dict(cases=len(rows), next_press=next_press, complete=completed,
                failed_by_next_press=len(rows) - next_press, lost_later=next_press - completed,
                matched_decisions=sum(row["matched"] for row in rows))


def main(args):
    assert sha256((HERE / "skip_delay.py").read_bytes()).hexdigest() == SINGLE
    single = run_path(str(HERE / "skip_delay.py"))
    study = args.benchmarks / "round-entry/still-questions"
    replay = run_path(str(study / "replay.py"))
    summary = replay["pinned"](study / "episodes/summary.json", SUMMARY)
    original = replay["pinned"](study / "replay-candidate.json", REPLAY)
    registration = replay["pinned"](study / "registration.json", summary["registration"])
    freeze = replay["pinned"](study / "freeze.json", registration["freeze"])
    replay["library"]["opening"]["installed"](args)
    coverage, rows = {}, []
    for game, source in single["recorded_games"](args, replay, summary, freeze):
        assert list(source) == list(range(4, 1197, 4))
        coverage[game] = {}
        for delays in SCHEDULES:
            windows = list(eligible(source, delays, single["delivery"]))
            active = [window for window in windows if window["active_through_both"]]
            label = "+".join(map(str, delays))
            coverage[game][label] = dict(eligible=len(windows), active=len(active))
            if not windows:
                continue
            choices = {"first": windows[0]}
            if active and active[0] != windows[0]:
                choices["held"] = active[0]
            for kind, case in choices.items():
                result = compare(replay, single["delivery"], source, case, delays)
                rows.append(dict(game=game, schedule=label, selection=kind, **result))
    expected = {name for name, game in original["games"].items()
                if game["first_difference_from_recorded_frame"] is None}
    assert set(coverage) == expected
    by_schedule = {}
    for label in ("200+200", "200+400"):
        group = [row for row in rows if row["schedule"] == label]
        by_schedule[label] = dict(eligible=sum(game[label]["eligible"] for game in coverage.values()),
                                  active=sum(game[label]["active"] for game in coverage.values()),
                                  first=totals([row for row in group if row["selection"] == "first"]),
                                  held=totals([row for row in group if row["selection"] == "held"]))
    return dict(notebook=args.pin, source_replay=REPLAY, totals=totals(rows),
                by_schedule=by_schedule, coverage=coverage, cases=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda value: Path(value).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(main(cli.parse_args()), indent=2, allow_nan=False))
