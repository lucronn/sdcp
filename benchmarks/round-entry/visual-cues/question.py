"""Check the second question in the archived delayed minute, then vary its last observation."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


SUMMARY = "c79432e87970d199c0331508912d40c341677ae93c9940ed340e077a8405a652"


def camera(args, replay):
    from evidence import Recordings

    folder = args.benchmarks / "round-entry/late-skip"
    report = replay["pinned"](folder / "live.json", SUMMARY)
    archive = folder / "live-pictures.tar.xz"
    assert replay["digest"](archive) == report["archive"]["sha256"]
    player = report["players"]["candidate"]
    source, wires = {}, sha256()
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        reader = Recordings(args.benchmarks)
        assert reader.restore(archive, report["order"], root) == report["archive"]["pictures"]
        replay["library"]["opening"]["panel"]["verify_files"](root / "candidate", player["evidence"])
        for action, context, obs, tools, _ in replay["library"]["requests"](args, root / "candidate", player):
            wires.update(bytes.fromhex(context["wire_sha256"]))
            assert action["tool"] == ("press_key" if obs["frame"] in (4, 96) else "skip")
            source[obs["frame"]] = obs, tools
    assert len(source) == 298 and wires.hexdigest() == player["ordered_requests"]
    return source, player


def check(args):
    rounds = args.benchmarks / "round-entry"
    replay = run_path(str(rounds / "still-questions/replay.py"))
    faults = run_path(str(rounds / "late-skip/test_faults.py"))
    replay["library"]["opening"]["installed"](args)
    records, player = camera(args, replay)
    parent = args.pin == player["notebook"]
    before = {4: 100, 96: 100}
    results = {}

    def trial(name, source, through, tap=None):
        expected = dict(before)
        if tap and not parent:
            expected[tap] = 100
        presses = faults["check"](replay["play"], name, source, through, expected)
        results[name] = dict(last_frame=through, presses=presses)

    trial("original", records, 380, 380)
    for end, valid in ((424, True), (440, False)):
        source = dict(records)
        faults["delayed"](source, 376, end - 376)
        trial("still visible" if valid else "expired", source, end, end if valid else None)
    source = dict(records)
    current, tools = deepcopy(records[380])
    frames = current["frames"]
    frames[-2] = (frames[-2][0], records[376][0]["image"])
    source[380] = current, tools
    trial("unconfirmed change", source, 384, 384)
    if not parent:
        # Test the same board after a hypothetical acceptance. Preserve the
        # recorded pictures, editing the receipt and program for the extra tap.
        source = dict(records)
        down, idle = records[100][0]["program"]
        down = dict(down, start_frame=384, end_frame=386)
        idle = dict(idle, start_frame=386, end_frame=386 + current["info"]["watchdog_frames"])
        for frame in range(384, 433, 4):
            packet, tools = deepcopy(records[frame])
            packet["program"] = [idle]
            if frame == 384:
                packet["last_action"]["tool"] = "press_key"
                packet["program"] = [down, idle]
                packet["held"]["keys"] = ["Space"]
                packet["program_left_s"] = .1
            source[frame] = packet, tools
        trial("same answer still on screen", source, 432, 380)
    return dict(notebook=args.pin, original=SUMMARY, requests=player["ordered_requests"], tests=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2, allow_nan=False))
