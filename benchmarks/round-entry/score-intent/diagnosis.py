"""After selection, isolate the retry wording on the six recorded opening packets."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


CAMERAS = "5c5ffd5689e26ec63fb4d69e73e9e31de261c9a8d68784d5843c52de5bf1bc7a"
# These edits belong to the organizer. No controls, pictures or goal words are replaced.
RETRY = (
    "If you get a game over before time runs out, feel free to try again.",
    "You can play again after a game over if there's still time.",
    "If the game ends early, you're welcome to start over.",
    "Got a game over? You can give it another go with the time left.",
    ", and you can try again if you see game over",
    "If it's game over with time to spare, you may take another shot.",
)


def first(step, packet, tools, description):
    from agent import Agent

    info = dict(packet["info"], description=description)
    return step(Agent(), (packet, tools), info["controls"], info=info)


def evaluate(args):
    helper = args.benchmarks / "round-entry/visible-turns/replay.py"
    assert sha256(helper.read_bytes()).hexdigest() == CAMERAS
    cameras = run_path(str(helper))["Cameras"](args)
    read = cameras.live.read
    outcome = read(args.out / "outcome.json")
    summary = read(args.out / "summary.json", outcome["summary"])
    plan = read(args.out / "registration.json", summary["registration"])
    assert args.pin == summary["players"]["candidate"] == plan["players"]["candidate"]
    games = {}
    for name, phrase in zip(plan["names"], RETRY, strict=True):
        turn, packet, tools = cameras.rows(args.out, name, summary, args.pin)[0]
        assert packet["frame"] == 4
        info = packet["info"]
        registry = plan["games"][name]["registry"]
        assert info["controls"] == registry["controls"] and info["description"] == registry["description"]
        goal = info["description"]
        assert goal.count(phrase) == 1
        reduced = goal.replace(phrase, "").strip()
        original = first(cameras.opening.step, packet, tools, goal)
        assert original == turn["action"]
        edited = first(cameras.opening.step, packet, tools, reduced)
        games[name] = dict(original=original, edited=edited, removed=phrase, reduced=reduced)
    changed = [name for name, row in games.items() if row["original"][0] == "skip" and row["edited"][0] == "press_key"]
    return dict(player=args.pin, summary=outcome["summary"], games=games, new_starts=changed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    cli.add_argument("out", type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
