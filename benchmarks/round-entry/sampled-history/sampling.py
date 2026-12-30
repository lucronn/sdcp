"""Replay delayed skips using the organizer's browser retention and observation sampling."""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace


SUMMARY = "30bcc333b1eeaf39910ecbc6f617abf3981f20f90219898a4fc7278c15e3dd3c"
SKIP = ("skip", {})
TAP = ("press_key", {"key": "Space", "hold_ms": 100})


def sample(pictures, start, end, compact):
    from gga.browser import picture_kept
    from gga.game import pick_history

    if compact:
        pictures = [item for item in pictures if picture_kept(item[0], end, start)]
    return [(t, image) for _, t, image in pick_history(pictures, start + 1, end - 4)]


def timeline(control):
    """Exercise every grid spacing up to 90 seconds. Only timestamps are under test here."""
    from agent import OneKeyTiming

    start = 80
    state = SimpleNamespace(frame=start)
    shapes = {}
    for compact in (False, True):
        accepted = []
        rejected = []
        for gap in range(4, 1801, 4):
            end = start + gap
            earlier = [(t, t / 20, b"clock") for t in range(start + 1, end - 3)]
            packet = SimpleNamespace(frame=end, elapsed_s=end / 20, held={},
                                     last_action={"frame": end, "received_frame": end - 1},
                                     frames=[(t / 20, b"clock") for t in range(end - 3, end + 1)],
                                     history=sample(earlier, start, end, compact))
            valid = OneKeyTiming.valid_timeline(state, packet, gap - 4)
            (accepted if valid else rejected).append(gap)
        assert len(accepted) + len(rejected) == 450
        assert rejected == (list(range(36, 1801, 4)) if control and compact else [])
        shapes["retained" if compact else "full"] = dict(accepted=len(accepted), rejected=len(rejected),
                                                       first_rejected_frames=rejected[0] if rejected else None)
    return shapes


def gap_packet(records, start, end, compact=True):
    from gga.game import counted_frame, effect_point

    earlier = []
    for tick in range(start + 4, end, 4):
        earlier.extend((round(t * 20), t, image) for t, image in records[tick][0]["frames"])
    packet = deepcopy(records[end][0])
    latency = (end - start - 4) / 20
    received = counted_frame(start + 1, start, latency, 20)
    assert 4 * effect_point(received, start // 4, 4) == end
    packet["history"] = sample(earlier, start, end, compact)
    packet["last_action"].update(tool="skip", received_frame=received, run_frame=start + 1, wall_latency_s=latency)
    return packet


def play_through(play, records, start, packet, through):
    from agent import Agent

    player = Agent()
    end = packet["frame"]
    for tick in range(4, through + 1, 4):
        if start < tick < end:
            continue
        source, tools = records[tick][:2]
        action = play(player, packet if tick == end else source, tools)
        if tick == through:
            return action
        assert action == (TAP if tick == 4 else SKIP), (start, end, tick, action)


def damaged(records, start, end):
    original = gap_packet(records, start, end)
    history = original["history"]
    dense = gap_packet(records, start, end, False)["history"]
    different = [i for i, pair in enumerate(zip(history, dense, strict=True)) if pair[0] != pair[1]]
    assert len(different) >= 2
    mixed = history.copy()
    mixed[different[0]] = dense[different[0]]
    assert mixed != dense and mixed != history
    yield "hybrid", dict(original, history=mixed)
    yield "missing", dict(original, history=history[1:])
    yield "reordered", dict(original, history=list(reversed(history)))
    yield "duplicate", dict(original, history=[history[0], *history[:-1]])
    yield "empty picture", dict(original, history=[(history[0][0], b""), *history[1:]])
    yield "wrong clock", dict(original, history=[(history[0][0] + .001, history[0][1]), *history[1:]])
    yield "refused", dict(original, last_action=dict(original["last_action"], ok=False, refused=True))


def test_game(play, records, due, control):
    assert records[4][2] == records[due][2] == TAP
    assert all(records[t][2] == SKIP for t in range(8, due, 4))
    trials = []
    for gap in range(4, 73, 4):
        start = due - gap
        full = gap_packet(records, start, due, False)
        compact = gap_packet(records, start, due)
        assert play_through(play, records, start, full, due) == TAP
        action = play_through(play, records, start, compact, due)
        assert action == (SKIP if control and gap >= 36 else TAP), (gap, action)
        trials.append(dict(delay_ms=(gap - 4) * 50, requested_at=start, reply_at=due,
                           full=[round(t * 20) for t, _ in full["history"]],
                           retained=[round(t * 20) for t, _ in compact["history"]],
                           full_action=TAP, retained_action=action))
    # Verify the impact survives until the next press even if the reply landed earlier.
    early = play_through(play, records, 24, gap_packet(records, 24, 60), due)
    assert early == (SKIP if control else TAP)
    withheld = []
    for name, packet in damaged(records, due - 36, due):
        assert play_through(play, records, due - 36, packet, due) == SKIP, name
        withheld.append(name)
    return dict(first_gameplay_press=due, trials=trials, damaged_withheld=withheld, after_early_delivery=early)


def check(args):
    rounds = args.benchmarks / "round-entry"
    source = rounds / "visual-cues"
    replay = run_path(str(rounds / "still-questions/replay.py"))
    summary = replay["pinned"](source / "episodes/summary.json", SUMMARY)
    replay["library"]["opening"]["installed"](args)
    from agent import Agent
    from evidence import Recordings
    import gga.browser
    import gga.game

    kit = {module.__name__: replay["digest"](Path(module.__file__)) for module in (gga.browser, gga.game)}
    control = args.pin == summary["players"]["candidate"]
    persistent = Agent()
    reader = Recordings(args.benchmarks)
    games = {}
    for name in summary["names"]:
        folder = source / "episodes/games" / name
        card = replay["pinned"](folder / "capture.json", summary["games"][name]["capture"])
        archive = folder / "pictures.tar.xz"
        assert replay["digest"](archive) == card["archive"]["sha256"]
        ordinary = {}
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(archive, card["order"], root) == card["archive"]["pictures"]
            for role in card["order"]:
                player = card["players"][role]
                ordinary[role] = replay["compare"](args, persistent, root / role, player, role == "candidate")
            player = card["players"]["candidate"]
            stream = replay["library"]["requests"](args, root / "candidate", player)
            records = {p["frame"]: (p, tools, (row["tool"], row["params"])) for row, _, p, tools, _ in stream}
            assert ordinary["candidate"]["replies"] == summary["verified_replies"][name]["candidate"]["replies"]
            due = ordinary["candidate"]["presses"][1][0]
            games[name] = dict(ordinary=ordinary, **test_game(replay["play"], records, due, control))

    # A later COUNT recording would contain the effect of the answer, so use the
    # older no-answer camera when testing a delay past the end of the opportunity.
    old = run_path(str(rounds / "still-questions/test_counter.py"))
    history, inputs = old["puzzles"]["camera"](args, old["replay"])
    records = {p["frame"]: (p, tools) for p, tools in history}
    expired = gap_packet(records, 88, 152)
    assert any(image == records[92][0]["image"] for _, image in expired["history"])
    assert all(image != records[92][0]["image"] for _, image in expired["frames"])
    assert play_through(replay["play"], records, 88, expired, 168) == SKIP
    trials = [t for g in games.values() for t in g["trials"]]
    return dict(notebook=args.pin, camera_summary=SUMMARY, kit=kit, clock=timeline(control),
                presses=sum(t["retained_action"] == TAP for t in trials), cases=len(trials),
                expired=dict(inputs=inputs, withheld_through=168), games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2, allow_nan=False))
