"""Regrade full-length SDK games played by the packaged, three-change player."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


GAMES = ("floater", "antlion", "forfour", "rolfrg")


def confirm(args):
    tools = run_path(str(Path(__file__).with_name("replay.py")))
    judge, plan, player = tools["panel"](args)
    from board_trial import record
    from evidence import Recordings
    from panel import digest, read
    from registry import encoded
    from regrade import prefix

    reference = read(args.panel)
    assert player["notebook"] == reference["release"] == reference["notebook"]
    assert reference["variant"] == "movement" and reference["score_targets_met"]
    assert reference["build"] == digest(args.build / "build.json")
    changed = {k for k, v in reference["games"].items() if v["paired"]["first_difference"] is not None}
    assert changed == set(GAMES)
    args.variant = "movement"
    if args.scratch:
        args.names = list(GAMES)
        record(args, judge, plan, player, "combined")

    rounds = args.benchmarks / "round-entry"
    restored = run_path(str(rounds / "tap-response/compare.py"))["restored"]
    archive = Recordings(args.benchmarks)
    games = {}
    for name in GAMES:
        case = plan["games"][name]
        row = reference["games"][name]
        src = args.results / name
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            pin, before, selected, source = tools["trajectory"](args, judge, archive, case, root, restored)
            assert row["source"] == source and row["parent_result"] == pin
            live = root / "fresh"
            live.mkdir()
            actual = restored(judge, archive, case, src, "combined", live, player)
            card, images, commands = actual
            assert images == selected[1] and commands == selected[2]
            assert card["steps"] == 299 and card["pictures"] == 1196 and card["receipts"] == 298
            assert card["scores"] == row["scores"] and encoded(commands) == row["actions_sha256"]
            paired = prefix(before, actual)
            assert all(row["paired"][k] == value for k, value in paired.items())
            capture = src / "capture.json"
            games[name] = dict(capture=digest(capture), requests=card["ordered_requests"],
                               commands=encoded(commands), invalid=len(read(capture)["invalid"]),
                               matched=card["steps"], pictures=card["pictures"], receipts=card["receipts"],
                               before=row["parent"]["60"]["points"], after=card["scores"]["60"]["points"],
                               calls=card["calls"], live_ms=card["relay_ms"], **paired)
    totals = {key: sum(game[key] for game in games.values()) for key in ("matched", "pictures", "receipts", "invalid")}
    totals["maximum_ms"] = max(game["live_ms"]["maximum"] for game in games.values())
    return dict(player=player["notebook"], panel=digest(args.panel), totals=totals, games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "source", "cache", "build", "panel", "recordings", "results"):
        parser.add_argument(key, type=lambda value: Path(value).resolve())
    parser.add_argument("--scratch", type=lambda value: Path(value).resolve(),
                        help="Play all four games again, saving the new captures under results")
    parser.add_argument("--retry-invalid", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    print(json.dumps(confirm(parser.parse_args()), indent=2, allow_nan=False))
