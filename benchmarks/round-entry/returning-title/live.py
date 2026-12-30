"""Regrade the three returning-title cameras and replay each on its own new server."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from PIL import Image


LONG = "362d85ff5b8beb73d79949373888f55f76ce6bb8d275afd956a1bc8046294cce"
SHORT = "d96beb2841f5c6faae6e7b84e0b1334f8f89bfe2a7726cf183a8bb611fa299f4"
HELPERS = {
    "sampled-history/duration.py": "50580123050a018e5c6e5cc0401fdaf2c6d78b1d8dc54f0834218865dfa95fcf",
    "first-round/play.py": "1a2a549e028031d35a94f1925344c5480dd385386409228266d1ed1223e18b90",
    "round-instructions/play.py": "da181c194d0f12b1e5bcbc17ed3db485dfd9a4f40064ffd8acfdb6279c1fbaa9",
}
ROLE = "candidate"
TAP = ["press_key", {"key": "Space", "hold_ms": 100}]


def originals(rounds, pinned, extended, player):
    study = rounds / "sampled-history"
    prior = pinned(study / "duration.json", LONG)
    assert extended["game"] == prior["game"] and extended["seconds"] == prior["seconds"]
    yield extended, player, prior["recorded"], study / "ten-minutes.tar.xz", prior["archive"], [ROLE]

    study = rounds / "first-round"
    summary = pinned(study / "episodes/summary.json", SHORT)
    plan = pinned(study / "registration.json", summary["registration"])
    lock = pinned(study / "freeze.json", plan["freeze"])
    for name in ("bwalls", "liftup"):
        case = plan["games"][name]
        folder = study / "episodes/games" / name
        card = pinned(folder / "capture.json", summary["games"][name]["capture"])
        assert card["registration"] == summary["registration"] and card["game"] == case["game"] == name
        assert case["seconds"] == card["seconds"] == 60 and card["seed"] == case["seed"]
        yield (case, lock["players"][ROLE], card["players"][ROLE], folder / "pictures.tar.xz",
               card["archive"], card["order"])


def title_runs(folder, views):
    """Compare every decoded pixel below the top fifth, independently of the player."""
    def field(key):
        with Image.open(folder / "pictures" / (key + ".jpg")) as image:
            area = image.crop((0, image.height // 5, image.width, image.height))
            return area.convert("RGB").tobytes()

    opening = field(views[0])

    @lru_cache(None)
    def matches(key):
        return field(key) == opening

    for same, group in groupby(enumerate(views, 1), key=lambda row: matches(row[1])):
        if same:
            frames = [frame for frame, _ in group]
            first, last = frames[0], frames[-1]
            # All four pictures ending on the decision grid must match.
            packet = ((first + 6) // 4) * 4
            if packet <= last:
                yield first, last, packet


def launches(folder, views, moves, practice, motion):
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    pictures = json.loads((folder / "pictures.json").read_bytes())
    presses = {i * 4: practice["physical"](move) for i, move in enumerate(moves, 1) if move[0] == "press_key"}
    runs = list(title_runs(folder, views))
    assert runs[0][2] == 4 and presses[4] == TAP

    def delivered(frame):
        # Judge.measure has checked each following receipt, program and held state.
        pos = frame // 4
        if pos == len(turns):
            return None
        assert not pictures[pos - 1]["held"]["keys"]
        assert turns[pos]["previous"]["ok"] and pictures[pos]["held"]["keys"] == ["Space"]
        return turns[pos]["frame"]

    events = []
    for i, (first, last, packet) in enumerate(runs):
        taps = [frame for frame in presses if first <= frame <= last]
        assert not taps or (taps == [packet] and presses[packet] == TAP), taps
        delivery = delivered(packet) if taps else None
        event = dict(first_frame=first, last_frame=last, packet=packet, packet_s=packet / 20,
                     requested=bool(taps), delivery=delivery, confirmed_play=False)
        if i:
            previous = max(frame for frame in presses if frame < first)
            pause = views[previous + 4:first - 1]
            event["prior_still_frames"] = max((len(list(g)) for _, g in groupby(pause)), default=0)
            if taps:
                assert events[-1]["confirmed_play"] and event["prior_still_frames"] >= 20
        events.append(event)
        if delivery is None:
            continue
        if delivery < len(views):
            assert not pictures[delivery // 4]["held"]["keys"]
            event["released_by"] = delivery + 4
        stop = runs[i + 1][0] if i + 1 < len(runs) else len(views) + 1
        play = next((frame for frame in presses if last < frame < stop), None)
        if play is None:
            continue
        receipt = delivered(play)
        departure = motion(folder, views, delivery, play)
        current = motion(folder, views, play - 4, play)
        event.update(first_play=play, first_play_delivery=receipt, motion_after_delivery=departure,
                     motion_at_first_play=current, confirmed_play=bool(receipt and len(departure) >= 2 and current))
    starts = sum(row["delivery"] is not None for row in events)
    return dict(delivered_starts=starts, relaunches=starts - 1, complete_returns=len(events) - 1,
                relaunches_with_play=sum(row["confirmed_play"] for row in events[1:]), events=events)


def restore(reader, archive, pin, root, roles):
    assert sha256(archive.read_bytes()).hexdigest() == pin, archive
    if root.exists():
        raise FileExistsError(root)
    distinct = reader.restore(archive, roles, root)
    return dict(sha256=pin, bytes=archive.stat().st_size, pictures=distinct, roles=len(roles))


def audit(args, root, duration, prior, judge, reader, player, original, expected):
    case, older, recorded, previous, meta, roles = original
    name = case["game"]
    practice = prior["practice"]
    earlier = restore(reader, previous, meta["sha256"], root / "old", roles)
    assert all(earlier[k] == v for k, v in meta.items())
    before = judge.measure(root / "old" / ROLE, case, ROLE, older)
    assert before[0] == recorded
    filename = name + ".tar.xz"
    if args.mode == "pack":
        folder = args.episodes / "scratch" / name / ROLE
        judge.installed(folder / "notebook", player)
        archive = root.parent / filename
        pin = reader.pack({ROLE: folder}, archive)["sha256"]
    else:
        archive = args.episodes / filename
        pin = expected["games"][name]["archive"]["sha256"]
    details = restore(reader, archive, pin, root / "new", [ROLE])
    camera = root / "new" / ROLE
    after = judge.measure(camera, case, ROLE, player)
    card = after[0]
    assert card["distinct"] == details["pictures"] and card["steps"] == case["seconds"] * 5 - 1
    comparison = practice["comparison"](before, after)

    def describe(folder, result):
        scorecard, frames, actions = result
        activity = duration["activity"](frames, actions)
        activity["longest_skip_intervals_s"] = activity["longest_skips"] / 5
        titles = launches(folder, frames, actions, practice, prior["motion"])
        return dict(recorded=scorecard, activity=activity, titles=titles)

    old = describe(root / "old" / ROLE, before)
    new = describe(camera, after)
    boundary = old["titles"]["events"][1]["packet"]
    assert comparison["first_difference"] == comparison["first_exact_difference"] == boundary
    assert comparison["left_action"] == ["skip", {}] and comparison["right_action"] == TAP
    assert new["titles"]["events"][1]["packet"] == boundary
    replay = duration["replay"](args, judge, camera, card, player, root / "notebook")
    horizon = str(case["seconds"])
    delta = card["scores"][horizon]["points"] - recorded["scores"][horizon]["points"]
    return dict(seconds=case["seconds"], seed=case["seed"], original_archive=earlier, archive=details,
                previous=old, live=new, comparison=comparison, replay=replay, points_delta=delta,
                improved=delta > 0 and new["titles"]["relaunches_with_play"] > 0)


def main(args):
    rounds = args.benchmarks / "round-entry"
    if args.mode == "restore":
        reader = run_path(str(rounds / "one-key/evidence.py"))["Recordings"](args.benchmarks)
        return restore(reader, args.archive, args.pin, args.output, [ROLE])
    for source, pin in HELPERS.items():
        assert sha256((rounds / source).read_bytes()).hexdigest() == pin, source
    duration = run_path(str(rounds / "sampled-history/duration.py"))
    prior = run_path(str(rounds / "first-round/play.py"))
    extended, recorded, player, judge, reader = duration["setup"](args)
    report = args.episodes.parent / "live.json"
    packing = args.mode == "pack"
    expected = None if packing else prior["read"](report)
    games = {}
    with TemporaryDirectory(dir=args.episodes if packing else None) as tmp:
        for original in originals(rounds, prior["pinned"], extended, recorded):
            name = original[0]["game"]
            print("Verifying", name, file=sys.stderr, flush=True)
            games[name] = audit(args, Path(tmp) / name, duration, prior, judge, reader,
                                player, original, expected)
        result = dict(notebook=args.pin, duration=LONG, first_round=SHORT, games=games)
        if packing:
            for archive in Path(tmp).glob("*.tar.xz"):
                target = args.episodes / archive.name
                if target.exists():
                    assert prior["digest"](target) == prior["digest"](archive), target
                else:
                    target.hardlink_to(archive)
            prior["practice"]["save"](report, result)
        else:
            assert expected == result, "Published report differs from regrade"
    return dict(live=prior["digest"](report), matching=sum(game["replay"]["matching"] for game in games.values()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("pack", "check"):
        cli = modes.add_parser(mode, allow_abbrev=False)
        for key in ("benchmarks", "kit", "source", "cache", "notebook"):
            cli.add_argument(key, type=Path)
        cli.add_argument("pin")
        cli.add_argument("episodes", type=Path)
    cli = modes.add_parser("restore", allow_abbrev=False)
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("archive", type=Path)
    cli.add_argument("pin")
    cli.add_argument("output", type=Path)
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    for key, value in vars(args).items():
        if isinstance(value, Path):
            setattr(args, key, value.resolve())
    print(json.dumps(main(args), indent=2, allow_nan=False))
