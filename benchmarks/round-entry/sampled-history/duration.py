"""Regrade a ten-minute practice camera and replay every request through a fresh notebook server."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import takewhile
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


SUMMARY = "30bcc333b1eeaf39910ecbc6f617abf3981f20f90219898a4fc7278c15e3dd3c"
GAME = "dmissile"
ROLE = "candidate"
SECONDS = 600


def setup(args):
    rounds = args.benchmarks / "round-entry"
    previous, shared = rounds / "visual-cues", rounds / "one-key"
    helpers = run_path(str(previous / "live.py"))
    pinned, verify = helpers["pinned"], helpers["verify_files"]
    summary = pinned(previous / "episodes/summary.json", SUMMARY)
    plan = pinned(previous / "registration.json", summary["registration"])
    lock = pinned(previous / "freeze.json", summary["freeze"])
    assert plan["freeze"] == summary["freeze"] and plan["games"] == lock["games"]
    case = plan["games"][GAME]
    recorded = lock["players"][ROLE]
    assert case["game"] == GAME and case["seed"] == summary["games"][GAME]["seed"]
    assert recorded["notebook"] == summary["players"][ROLE] == summary["games"][GAME]["live"][ROLE]["notebook"]
    assert lock["fps"] == 20 and lock["grid_frames"] == 4
    runtime = pinned(shared / "freeze.json", lock["practice_lock"])
    verify(args.benchmarks, runtime["readers"])
    verify(shared, runtime["scorer"])
    verify(args.source, {"practice_notebook.py": runtime["practice"]})
    verify(args.cache, {"bundle.js": runtime["bundle"]})
    verify(args.kit, runtime["sdk"])
    sys.path.insert(0, str(shared))
    from evidence import Recordings
    from regrade import Judge

    judge = Judge(args.benchmarks, args.kit, args.cache)
    candidate = judge.identity(args.notebook)
    assert candidate["notebook"] == args.pin, "Wrong replay notebook"
    return dict(case, seconds=SECONDS), recorded, candidate, judge, Recordings(args.benchmarks)


def activity(views, moves):
    """Measure the terminal run of identical JPEGs separately from uninterrupted skips."""
    last_press = None
    skipped = longest = 0
    for index, (tool, params) in enumerate(moves, 1):
        if tool == "skip":
            skipped += 1
            longest = max(longest, skipped)
            continue
        assert tool == "press_key" and params["key"] == "Space"
        skipped = 0
        delivery = 4 * (index + 1) if index < len(moves) else None
        last_press = dict(request_frame=4 * index, request_s=index / 5, hold_ms=params.get("hold_ms", 100),
                          delivery_frame=delivery, delivery_s=delivery / 20 if delivery else None)
    count = sum(1 for _ in takewhile(lambda key: key == views[-1], reversed(views)))
    first = len(views) - count + 1
    still = dict(sha256=views[-1], first_frame=first, first_s=first / 20, last_frame=len(views),
                 last_s=len(views) / 20, pictures=count, span_s=(count - 1) / 20)
    return dict(last_press=last_press, longest_skips=longest, trailing_skips=skipped,
                trailing_skip_intervals_s=skipped / 5, final_picture=still)


def replay(args, judge, folder, card, candidate, installed, frames=None):
    sys.path.insert(0, str(args.source))
    participant = run_path(str(args.benchmarks / "unfamiliar-paddle/camera_replay.py"))["participant"]
    actions, wires = sha256(), sha256()
    with participant(args.source, args.kit, args.notebook, installed) as (client, identity):
        assert identity == args.pin
        judge.installed(installed, candidate)
        stream = judge.camera(folder, card["steps"], client.serialize_request)
        if frames is None:
            frames = range(4, card["steps"] * 4 + 1, 4)
        for frame, (row, context, _, _, request) in zip(frames, stream, strict=True):
            assert row["frame"] == frame
            reply = client.send("predict", request)
            assert not (reply.get("meta") or {}).get("error"), row["frame"]
            action = [reply["tool"], reply["params"]]
            assert action == [row["tool"], row["params"]], f"Changed reply at frame {row['frame']}"
            actions.update(json.dumps(action, sort_keys=True).encode() + b"\n")
            wires.update(bytes.fromhex(context["wire_sha256"]))
    assert wires.hexdigest() == card["ordered_requests"]
    return dict(notebook=identity, matching=card["steps"], replies=actions.hexdigest(),
                ordered_requests=wires.hexdigest())


def main(args):
    case, recorded, candidate, judge, reader = setup(args)
    packing = args.mode == "pack"
    if packing:
        args.archive.parent.mkdir(parents=True, exist_ok=True)
        if args.archive.exists():
            raise FileExistsError(args.archive)
    with TemporaryDirectory(dir=args.archive.parent if packing else None) as tmp:
        root = Path(tmp)
        archive = root / "camera.tar.xz" if packing else args.archive
        if packing:
            pin = reader.pack({ROLE: args.original}, archive)["sha256"]
        else:
            pin = args.archive_sha256
        assert sha256(archive.read_bytes()).hexdigest() == pin, "Changed camera archive"
        distinct = reader.restore(archive, [ROLE], root / "camera")
        folder = root / "camera" / ROLE
        card, views, moves = judge.measure(folder, case, ROLE, recorded)
        assert card["distinct"] == distinct and card["steps"] == SECONDS * 5 - 1
        verified = replay(args, judge, folder, card, candidate, root / "notebook")
        report = dict(original_summary=SUMMARY, game=GAME, seconds=SECONDS,
                      archive=dict(sha256=pin, bytes=archive.stat().st_size, pictures=distinct),
                      recorded=card, activity=activity(views, moves), replay=verified)
        if packing:
            args.archive.hardlink_to(archive)
        return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("pack", "check"):
        cli = modes.add_parser(mode, allow_abbrev=False)
        for key in ("benchmarks", "kit", "source", "cache", "notebook"):
            cli.add_argument(key, type=Path)
        cli.add_argument("pin")
        cli.add_argument("archive", type=Path)
        if mode == "pack":
            cli.add_argument("original", type=Path)
        else:
            cli.add_argument("archive_sha256")
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    for field, value in vars(args).items():
        if isinstance(value, Path):
            setattr(args, field, value.absolute())
    print(json.dumps(main(args), indent=2, allow_nan=False))
