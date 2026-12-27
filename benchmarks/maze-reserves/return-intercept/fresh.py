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


def load_case(case, role, plan, index, cache, *, study=HERE):
    day, roles = plan["days"][case]
    assert roles == ["parent", "trial"] and plan["seconds"] == 240
    pin = read(study / plan[role + "_package"])
    release = read(study / plan["pins"][role])
    assert all(pin[key] == release[key] for key in ("notebook", "source"))
    label = f"ubuntu-{case}-{role}"
    sources = index["pairs"][label]
    archive = restore_member(sources["practice-records.tar.gz"], index, cache)
    rows, opening, card = verified_game(archive, role, day, plan["seconds"], pin)
    assert card["replies"] == 1199 and card["receipts"] == 1198
    with tarfile.open(archive) as files:
        audit = json.load(files.extractfile(role + "/audit.json"))
    card["first_uncertain_attempt"] = audit["first_uncertain_attempt"]
    card["restarts"] = audit["verified_restarts"]
    card["ending"] = audit["ending_hud"]
    card["attempts"] = []
    for attempt in audit["attempts"]:
        peak = attempt["peak"]
        row = rows[peak["frame"] // 4 - 1]
        assert row["frame"] == peak["frame"] and row["image_sha256"] == peak["sha256"]
        assert all(row["hud"][field] == peak[field] for field in ("floor", "nutrients", "battery", "score"))
        card["attempts"].append(dict(number=attempt["ordinal"], status=attempt["status"],
                                     peak_frame=peak["frame"], **row["hud"]))
    camera = sources[role + "-decisions.zst"]
    assert audit["storage"]["stream_bytes"] == index["files"][camera]["bytes"]
    return rows, opening, card, pin, camera


def replay_role(role, installed, kit, cache, plan, index, study, monitor):
    kit_pin = read(HERE.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json")
    assert len(kit_pin["files"]) == 102
    for name, digest in kit_pin["files"].items():
        assert sha256((kit / name).read_bytes()).hexdigest() == digest
    reports = {}
    for case in plan["days"]:
        rows, _, card, pin, camera = load_case(case, role, plan, index, cache, study=study)
        result = replay_camera(installed, kit, cache, camera, index, rows, pin, monitor=monitor)
        assert result["first_change"] is None and result["matched"] == card["replies"]
        reports[case] = result
        print(case, role, result["matched"], "matched", file=sys.stderr, flush=True)
    return reports


def compare_pair(selected, trial, events):
    left, first, parent = selected[:3]
    right, second, candidate = trial[:3]
    assert parent["seed"] == candidate["seed"] and first == second
    pairs = list(zip(left, right, strict=True))
    assert all(a["frame"] == b["frame"] for a, b in pairs)
    common = next((i for i, (a, b) in enumerate(pairs) if a["image_sha256"] != b["image_sha256"]), len(pairs))
    fork = next((i for i, (a, b) in enumerate(pairs) if move(a) != move(b)), None)
    first_change = None
    if fork is None:
        assert common == len(pairs) and parent["peak"] == candidate["peak"]
    else:
        assert fork < common
        a, b = pairs[fork]
        assert events and events[0]["frame"] <= a["frame"]
        first_change = dict(frame=a["frame"], seconds=a["seconds"], jpeg=a["image_sha256"],
                            selected=move(a), trial=move(b))
    assert (first["rows"], first["columns"], len(first["walls"])) == (20, 30, 600)
    return dict(opening_walls_sha256=sha256(first["walls"].encode()).hexdigest(),
                selected=parent, trial=candidate, common_pictures=common, first_change=first_change,
                delta=candidate["peak"]["score"] - parent["peak"]["score"])


def compare(selected, trial, events):
    pair = compare_pair(selected, trial, events)
    for event in events:
        row = trial[0][event["frame"] // 4 - 1]
        assert row["image_sha256"] == event["jpeg"] and row["frame"] == event["frame"]
        assert row["key"] == event["chosen"] and row["hud"]["floor"] == 1
        assert row["hud"]["battery"] == event["charge"]
    changed = sum(event["chosen"] != event["proposed"] for event in events)
    return dict(pair, guided=events, overrides=changed)


def measure_boards(cache, plan, index, replays, study, compare_board):
    assert len(plan["days"]) == 4
    boards = {}
    for case, (day, roles) in plan["days"].items():
        games = {}
        for role in roles:
            games[role] = load_case(case, role, plan, index, cache, study=study)
            report = replays[role][case]
            camera = games[role][4]
            assert report["camera_sha256"] == index["files"][camera]["sha256"]
            assert report["first_change"] is None and report["matched"] == games[role][2]["replies"]
        pair = compare_board(games["parent"], games["trial"], replays["trial"][case]["decisions"])
        boards[case] = dict(date=day, **pair)
    cards = [board[side] for board in boards.values() for side in ("selected", "trial")]
    coverage = {k: sum(card[k] for card in cards) for k in ("replies", "receipts", "restarts")}
    deltas = [board["delta"] for board in boards.values()]
    checks = dict(four_layouts=len({board["opening_walls_sha256"] for board in boards.values()}) == 4,
                  verified_attempts=all(card["first_uncertain_attempt"] is None for card in cards),
                  fresh_win=max(deltas) > 0, no_loss=min(deltas) >= 0)
    return dict(boards=boards, coverage=coverage, checks=checks, advance=all(checks.values()))


def results(cache, plan, index, replays):
    assert list(plan["days"]) == ["nov29", "nov30", "dec01", "dec02"]
    return measure_boards(cache, plan, index, replays, HERE, compare)


def run_series(script, study, monitor, assess):
    cli = ArgumentParser(description="Replay both installed players on four practice boards")
    cli.add_argument("cache", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("parent", type=Path)
    cli.add_argument("trial", type=Path)
    cli.add_argument("--role", choices=("parent", "trial"), help="Replay a single installation")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled")
    args.cache.mkdir(parents=True, exist_ok=True)
    plan = read(study / "series.json")
    index = read(study / "series-archives.json")
    if args.role:
        return replay_role(args.role, getattr(args, args.role).resolve(), args.kit.resolve(),
                           args.cache, plan, index, study, monitor if args.role == "trial" else None)
    # Each installed agent imports its own native libraries and module globals.
    replays = {}
    for role in ("parent", "trial"):
        command = [sys.executable, "-B", script, args.cache, args.kit, args.parent, args.trial, "--role", role]
        replays[role] = json.loads(subprocess.check_output(command))
    return assess(args.cache, plan, index, replays)


def main():
    return run_series(__file__, HERE, watch, results)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
