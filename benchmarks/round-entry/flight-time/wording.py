"""Replay identical organizer observations with labelled and named firing controls."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


R45 = "16800793c2210e11daf19b7857d4f5cd78bc26c71d680c99537fce223f3c1367"
SUMMARY = "09f273bf05be4dc4c7f54fc37e62f9e91a768d011deebd632ebcb6c4d6c98a6e"
OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
CAMERA = "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb"
BRIEFS = {
    "mortar": ("distance", "adjust distance", "fire"),
    "throwm": ("angle", "set the angle", "shoot"),
}
DELAYS = (0, 250, 450, 650, 850)
RANGE = "Hold Space to change the range. Release Space to throw."


def selected(player):
    timing = player.unfamiliar.timing or player.unfamiliar.first_round
    return timing.aim if timing else None


def controls(step, request, heading, hold, release, previous):
    from agent import Agent

    adverse = {
        "reversed": f"Release Space to {release}. Hold Space to {hold}.",
        "swapped effects": f"Hold Space to {release}. Release Space to {hold}.",
        "different key": f"Hold Space to {hold}. Release Z to {release}.",
        "conditional": f"Hold Space to {hold}. Release Space to {release} if ready.",
        "other hold": f"Hold Space to walk. Release Space to {release}.",
        "other release": f"Hold Space to {hold}. Release Space to jump.",
        "two holds": f"Hold Space to {hold}. Hold Space to run. Release Space to {release}.",
        "two releases": f"Hold Space to {hold}. Release Space to {release}. Release Space to jump.",
        "reversed labels": f"[Release] {release}\n[Hold] {hold}",
    }
    for case, text in adverse.items():
        player = Agent()
        step(player, request, heading + text)
        assert selected(player) is None, (case, text)
    player = Agent()
    step(player, request, heading + RANGE)
    aim = selected(player)
    mode = aim.mode if aim else None
    assert mode == (None if previous else "range"), mode
    return dict(rejected=adverse, range_control=RANGE, range_mode=mode)


def compare(args, game, delay, stream, step, card):
    from agent import Agent
    from gga.protocol import ToolSpec

    previous = args.pin == R45
    mode, hold, release = BRIEFS[game]
    labelled, plain = Agent(), Agent()
    wires = sha256()
    first_change = first_miss = checks = None
    labelled_requests = compared = matched = 0
    for index, (turn, wire, packet, tools, _) in enumerate(stream, 1):
        wires.update(bytes.fromhex(wire["wire_sha256"]))
        # Beyond a changed action, consume only the archived input hashes.
        if first_change:
            continue
        frame = packet["frame"]
        request = packet, [ToolSpec(**tool) for tool in tools]
        if index == 1:
            assert frame == 4
            original = packet["info"]["controls"]
            heading, marker, tail = original.partition("[Hold]")
            assert marker and "[Release]" in tail
            text = heading + f"Hold Space to {hold}. Release Space to {release}."
            if delay == 0:
                checks = controls(step, request, heading, hold, release, previous)
        assert packet["info"]["controls"] == original
        expected = step(labelled, request, original)
        aim = selected(labelled)
        assert aim and aim.mode == mode, (game, frame)
        recorded = [turn["tool"], turn["params"]]
        if expected != recorded:
            assert args.prefix and game == "mortar", (game, delay, frame, expected, recorded)
            first_change = dict(frame=frame, recorded=recorded, labelled=expected)
        labelled_requests += 1
        if first_miss:
            continue
        actual = step(plain, request, text)
        compared += 1
        other = selected(plain)
        if previous:
            assert other is None
        else:
            assert other and other.mode == mode, (game, frame, text)
            assert (other.shots, other.pending, other.tried) == (aim.shots, aim.pending, aim.tried)
        if actual != expected:
            assert previous, (game, delay, frame, expected, actual)
            first_miss = dict(frame=frame, labelled=expected, plain=actual)
        else:
            matched += 1
    assert index == card["steps"] and wires.hexdigest() == card["ordered_requests"]
    assert bool(first_miss) == previous
    if not first_change:
        assert len(aim.shots) >= 2
    return dict(game=game, delay_ms=delay, original_requests=wires.hexdigest(), labelled=original,
                plain=text, labelled_mode=aim.mode, plain_mode=other.mode if other else None,
                measured_holds_ms=sorted(50 * h for h in aim.shots),
                labelled_requests=labelled_requests, compared=compared, matched=matched, first_miss=first_miss,
                first_camera_change=first_change, entry_checks=checks)


def replay(args):
    rounds = args.benchmarks / "round-entry"
    script = rounds / "single-opening/opening.py"
    camera = args.benchmarks / "unfamiliar-paddle/camera_replay.py"
    assert sha256(script.read_bytes()).hexdigest() == OPENING
    assert sha256(camera.read_bytes()).hexdigest() == CAMERA
    opening = run_path(str(script))
    turns = run_path(str(camera))["camera_turns"]
    opening["installed"](args)
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client

    reader = Recordings(args.benchmarks)
    prior = rounds / "release-aim/episodes"
    old = opening["pinned"](prior / "summary.json", SUMMARY)
    old_cameras = args.pin == R45 or args.prefix
    summary = args.episodes / "summary.json"
    panel = opening["pinned"](summary, SUMMARY) if old_cameras else opening["read"](summary)
    role = "candidate" if old_cameras else "r46"
    assert panel["players"][role] == (R45 if old_cameras else args.pin)
    prior_rows = {(r["game"], r["delay_ms"]): r for r in old["ordinary"] + old["delayed"]}
    rows = panel["ordinary"] + panel["delayed"]
    assert sorted((r["game"], r["delay_ms"]) for r in rows) == sorted(prior_rows)
    assert len(rows) == 10 and set(prior_rows) == {(g, d) for g in BRIEFS for d in DELAYS}
    trials = []
    for row in rows:
        game, delay = row["game"], row["delay_ms"]
        folder = args.episodes / game / str(delay)
        capture = opening["pinned"](folder / "capture.json", row["capture"])
        assert (capture["game"], capture["delay_ms"], capture["seconds"]) == (game, delay, 60)
        card = capture["players"][role]
        assert card["notebook"] == panel["players"][role]
        assert card["steps"] == card["replay"]["matching"] == 299 - delay // 200
        assert card["ordered_requests"] == card["replay"]["ordered_requests"]
        if old_cameras or game == "throwm":
            folder = prior / game / str(delay)
            source = prior_rows[game, delay]
            original = opening["pinned"](folder / "capture.json", source["capture"])
            assert card["ordered_requests"] == original["players"]["candidate"]["ordered_requests"]
            assert card["replay"]["replies"] == original["players"]["candidate"]["replay"]["replies"]
            archive = original["archive"]
            roles = ["parent", "candidate"]
        else:
            archive = capture["archive"]
            roles = ["r46"]
        path = folder / "pictures.tar.xz"
        assert opening["digest"](path) == archive["sha256"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(path, roles, root) == archive["pictures"]
            opening["panel"]["verify_files"](root / roles[-1], card["evidence"])
            stream = turns(root / roles[-1], card["steps"], partial(Client.serialize_request, None))
            result = compare(args, game, delay, stream, opening["step"], card)
        trials.append(result)
        print(game, delay, result["matched"], result["first_miss"], file=sys.stderr, flush=True)
    labelled_requests = sum(t["labelled_requests"] for t in trials)
    compared = sum(t["compared"] for t in trials)
    matched = sum(t["matched"] for t in trials)
    if not args.prefix:
        assert labelled_requests == 2970
    if args.pin != R45:
        assert matched == compared == labelled_requests
    adverse = sum(len(t["entry_checks"]["rejected"]) for t in trials if t["entry_checks"])
    return dict(notebook=args.pin, summary=opening["digest"](summary), prefix_only=args.prefix,
                labelled_requests=labelled_requests, compared=compared, matched=matched,
                rejected=adverse, trials=trials)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("episodes", type=lambda p: Path(p).resolve())
    cli.add_argument("--prefix", action="store_true", help="Use R45 cameras until the first new labelled action")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(replay(cli.parse_args()), indent=2, allow_nan=False))
