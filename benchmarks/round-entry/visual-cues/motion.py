"""Test late first motion on verified organizer requests and controlled picture sequences."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


PRIOR = "3e3673a6ac3d1632c6c6a3abf45255c62364fd85618c8c6bd964e5f420c0a31a"
SUMMARY = "577ca5a83742e61627b0e464d68d23796d213b4e5abd1018c12b673763192797"
END = 120


def camera(args, replay, single, prior):
    """Validate the original minute before taking its pre-action prefix."""
    root = replay["HERE"]
    summary = replay["pinned"](root / "episodes/summary.json", SUMMARY)
    plan = replay["pinned"](root / "registration.json", summary["registration"])
    freeze = replay["pinned"](root / "freeze.json", plan["freeze"])
    original = prior["games"]["dmissile"]
    assert original["live"] and original["first_difference_from_recorded_frame"] is None
    assert original["inputs"] == replay["read"](root / "replay-candidate.json")["games"]["dmissile"]["inputs"]
    for game, timeline in single["recorded_games"](args, replay, summary, freeze):
        if game == "dmissile":
            break
    else:
        raise AssertionError("Missing the recorded opening")
    assert len(timeline) == original["requests"] == 299
    records = {}
    for frame, (packet, tools, move) in timeline.items():
        assert move == (("press_key", {"key": "Space", "hold_ms": 100}) if frame == 4 else ("skip", {}))
        assert not {"title", "genre", "game", "game_id"}.intersection(packet["info"])
        if frame <= END:
            records[frame] = packet, tools
    return records


def picture_sequence(records, changes):
    """Change only the pictures. Every frame from each specified time uses its new image."""
    result = {}
    for frame, (packet, tools) in records.items():
        frames = [(t, changes[max(f for f in changes if f <= round(t * 20))]) for t, _ in packet["frames"]]
        result[frame] = dict(packet, image=frames[-1][1], frames=frames), tools
    return result


def compare(args):
    root = args.benchmarks / "round-entry"
    replay = run_path(str(root / "still-questions/replay.py"))
    single = run_path(str(root / "late-skip/skip_delay.py"))
    faults = run_path(str(root / "late-skip/test_faults.py"))
    prior = replay["pinned"](root / "late-skip/unchanged.json", PRIOR)
    replay["library"]["opening"]["installed"](args)
    from agent import Agent

    records = camera(args, replay, single, prior)
    pictures = {round(t * 20): jpeg for packet, _ in records.values() for t, jpeg in packet["frames"]}
    assert sorted(pictures) == list(range(1, END + 1))
    changes = [f for f in range(2, END + 1) if pictures[f] != pictures[f - 1]]
    assert changes[:3] == [10, 79, 82]
    title, board, target = pictures[1], pictures[10], pictures[79]
    assert len({title, board, target}) == 3
    first = {4: 100}
    parent = args.pin == prior["notebook"]

    def positive(name, source, turn):
        # The original camera contains no response to a second press.
        # Stop the comparison at the first request that would change it.
        expected = first if parent else {4: 100, turn: 100}
        return faults["check"](replay["play"], name, source, turn, expected)

    original = positive("recorded opening", records, 80)
    tests = {}
    for onset in (37, 64, 113):
        source = picture_sequence(records, {1: title, 10: board, onset: target})
        name = f"target at {onset}"
        tests[name] = positive(name, source, ((onset + 3) // 4) * 4)
    for gap in (8, 12, 16):
        source = dict(records)
        faults["delayed"](source, 8, gap)
        name = f"launch response in history, gap {gap}"
        tests[name] = positive(name, source, 80)
    source = dict(records)
    faults["delayed"](source, 72, 8)
    tests["target after delayed skip"] = positive("current motion", source, 80)

    controls = {
        "still title": picture_sequence(records, {1: title}),
        "still board": picture_sequence(records, {1: title, 10: board}),
        "late first change": picture_sequence(records, {1: title, 21: board, 79: target}),
        "animated title": picture_sequence(records, {1: title, 3: board, 4: title, 10: board, 79: target}),
        "motion before delivery": picture_sequence(records, {1: title, 8: board, 10: title, 79: target}),
    }
    stale = picture_sequence(records, {1: title, 10: board, 79: target})
    faults["delayed"](stale, 76, 8)
    controls["target only in history"] = stale
    for name, frame, edit in (("opening refused", 8, {"ok": False, "refused": True}),
                              ("changed tool while still", 60, {"tool": "press_key"}),
                              ("wrong delivery", 80, {"frame": 76})):
        packet, tools = records[frame]
        receipt = dict(packet["last_action"], **edit)
        controls[name] = {**records, frame: (dict(packet, last_action=receipt), tools)}
    withheld = {}
    for name, source in controls.items():
        player = Agent()
        faults["check"](replay["play"], name, source, END, first, player)
        reset = first if parent else {4: 100, 80: 100}
        faults["check"](replay["play"], name + " reset", records, 80, reset, player)
        withheld[name] = dict(last_skip=END, reset_presses=reset)
    return dict(notebook=args.pin, camera=prior["games"]["dmissile"]["inputs"], changes=changes,
                images={f: sha256(pictures[f]).hexdigest() for f in (1, 10, 79)}, original=original,
                positive=tests, withheld=withheld)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(compare(cli.parse_args()), indent=2, allow_nan=False))
