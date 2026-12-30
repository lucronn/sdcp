"""Replay each candidate camera with only the original objective substituted."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace


CAMERAS = "5c5ffd5689e26ec63fb4d69e73e9e31de261c9a8d68784d5843c52de5bf1bc7a"


def compare(cameras, rows, original):
    from agent import Agent

    player = Agent()
    matched = 0
    first_difference = None
    for turn, packet, tools in rows:
        info = dict(packet["info"], description=original["description"])
        assert info["controls"] == original["controls"]
        reply = cameras.opening.step(player, (packet, tools), info["controls"], info=info)
        if reply == turn["action"]:
            matched += 1
        elif first_difference is None:
            # Later comparisons still use the recorded receipts and images.
            first_difference = packet["frame"]
    return dict(matched=matched, first_difference=first_difference)


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    helper = rounds / "visible-turns/replay.py"
    assert sha256(helper.read_bytes()).hexdigest() == CAMERAS
    cameras = run_path(str(helper))["Cameras"](args)
    read = cameras.live.read
    summary_pin = cameras.live.digest(args.out / "summary.json")
    summary = read(args.out / "summary.json", summary_pin)
    plan = read(args.out / "registration.json", summary["registration"])
    study = run_path(str(Path(__file__).with_name("study.py")))
    config = SimpleNamespace(benchmarks=args.benchmarks, out=args.out,
                             pins=summary["players"], comment=plan["public_comment"])
    assert plan == study["registration"](config, read)
    original = read(rounds / "one-key/registration.json", study["SOURCE"])

    games = {}
    for name in plan["names"]:
        rows = cameras.rows(args.out, name, summary, args.pin)
        assert len(rows) == 299
        games[name] = compare(cameras, rows, original["games"][name]["registry"])
    passed = all(row["matched"] == 299 for row in games.values())
    return dict(player=args.pin, summary=summary_pin, games=games, passed=passed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("out", type=lambda p: Path(p).resolve())
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(options), indent=2, allow_nan=False))
