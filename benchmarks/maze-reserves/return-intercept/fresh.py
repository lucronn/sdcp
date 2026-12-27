"""Replay and compare the first eight independent four-minute practice clocks."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from other_mazes import HERE, read, replay_camera, watch
from series import move, restore_member, verified_game


def load_case(case, role, plan, index, cache):
    day, roles = plan["days"][case]
    assert roles == ["parent", "trial"] and plan["seconds"] == 240
    pin = read(HERE / plan[role + "_package"])
    release = read(HERE / plan["pins"][role])
    assert all(pin[key] == release[key] for key in ("notebook", "source"))
    label = f"ubuntu-{case}-{role}"
    sources = index["pairs"][label]
    archive = restore_member(sources["practice-records.tar.gz"], index, cache)
    rows, opening, card = verified_game(archive, role, day, plan["seconds"], pin)
    assert card["replies"] == 1199 and card["receipts"] == 1198
    with tarfile.open(archive) as files:
        audit = json.load(files.extractfile(role + "/audit.json"))
    assert audit["first_uncertain_attempt"] is None
    card["restarts"] = audit["verified_restarts"]
    card["ending"] = audit["ending_hud"]
    camera = sources[role + "-decisions.zst"]
    assert audit["storage"]["stream_bytes"] == index["files"][camera]["bytes"]
    return rows, opening, card, pin, camera


def replay_role(role, installed, kit, cache, plan, index):
    kit_pin = read(HERE.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json")
    assert len(kit_pin["files"]) == 102
    for name, digest in kit_pin["files"].items():
        assert sha256((kit / name).read_bytes()).hexdigest() == digest
    reports = {}
    for case in plan["days"]:
        rows, _, card, pin, camera = load_case(case, role, plan, index, cache)
        result = replay_camera(installed, kit, cache, camera, index, rows, pin, monitor=watch if role == "trial" else None)
        assert result["first_change"] is None and result["matched"] == card["replies"]
        reports[case] = result
        print(case, role, result["matched"], "matched", file=sys.stderr, flush=True)
    return reports


def compare(selected, trial, events):
    left, first, parent = selected[:3]
    right, second, candidate = trial[:3]
    assert parent["seed"] == candidate["seed"] and first == second
    pairs = list(zip(left, right, strict=True))
    assert all(a["frame"] == b["frame"] for a, b in pairs)
    common = next((i for i, (a, b) in enumerate(pairs) if a["image_sha256"] != b["image_sha256"]), len(pairs))
    fork = next((i for i, (a, b) in enumerate(pairs) if move(a) != move(b)), None)
    changed = [event for event in events if event["chosen"] != event["proposed"]]
    for event in events:
        row = right[event["frame"] // 4 - 1]
        assert row["image_sha256"] == event["jpeg"] and row["frame"] == event["frame"]
        assert row["key"] == event["chosen"] and row["hud"]["floor"] == 1
        assert row["hud"]["battery"] == event["charge"]
    first_change = None
    if fork is None:
        assert common == len(pairs) and parent["peak"] == candidate["peak"]
    else:
        assert fork < common
        a, b = pairs[fork]
        assert events and events[0]["frame"] <= a["frame"]
        first_change = dict(frame=a["frame"], seconds=a["seconds"], jpeg=a["image_sha256"],
                            selected=move(a), trial=move(b))
    return dict(selected=parent, trial=candidate, common_pictures=common, first_change=first_change,
                guided=events, overrides=len(changed), delta=candidate["peak"]["score"] - parent["peak"]["score"])


def results(cache, plan, index, replays):
    assert list(plan["days"]) == ["nov29", "nov30", "dec01", "dec02"]
    boards = {}
    for case, (day, roles) in plan["days"].items():
        games = {}
        for role in roles:
            games[role] = load_case(case, role, plan, index, cache)
            report = replays[role][case]
            camera = games[role][4]
            assert report["camera_sha256"] == index["files"][camera]["sha256"]
            assert report["first_change"] is None and report["matched"] == games[role][2]["replies"]
        pair = compare(games["parent"], games["trial"], replays["trial"][case]["decisions"])
        boards[case] = dict(date=day, **pair)
    cards = [board[side] for board in boards.values() for side in ("selected", "trial")]
    coverage = {k: sum(card[k] for card in cards) for k in ("replies", "receipts", "restarts")}
    deltas = [board["delta"] for board in boards.values()]
    checks = dict(four_distinct_seeds=len({card["seed"] for card in cards}) == 4,
                  fresh_win=max(deltas) > 0, no_loss=min(deltas) >= 0)
    return dict(boards=boards, coverage=coverage, checks=checks, advance=all(checks.values()))


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("parent", type=Path)
    cli.add_argument("trial", type=Path)
    cli.add_argument("--role", choices=("parent", "trial"), help="Replay a single installation")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled")
    args.cache.mkdir(parents=True, exist_ok=True)
    plan = read(HERE / "series.json")
    index = read(HERE / "series-archives.json")
    if args.role:
        return replay_role(args.role, getattr(args, args.role).resolve(), args.kit.resolve(), args.cache, plan, index)
    # Each installed agent imports its own native libraries and module globals.
    replays = {}
    for role in ("parent", "trial"):
        command = [sys.executable, "-B", __file__, args.cache, args.kit, args.parent, args.trial, "--role", role]
        replays[role] = json.loads(subprocess.check_output(command))
    return results(args.cache, plan, index, replays)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
