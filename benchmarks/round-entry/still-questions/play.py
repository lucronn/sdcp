"""Capture the two rematches or verify all scores and first differing inputs from the cameras."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
panel = run_path(str(HERE / "panel.py"))
digest, pinned, read, require = (panel[key] for key in ("digest", "pinned", "read", "require"))
practice = run_path(str(HERE.parent / "round-instructions/play.py"))


class Audit:
    """Keep the action ledger while the referee has the verified pictures and receipts open."""

    def __init__(self, judge):
        self.judge = judge
        self.replies = {}

    def measure(self, folder, case, role, player):
        result = self.judge.measure(folder, case, role, player)
        turns = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
        pictures = read(folder / "pictures.json")
        replies = {}
        for i, (turn, picture, move) in enumerate(zip(turns, pictures, result[2], strict=True)):
            tool, params = practice["physical"](move)
            receipt = turns[i + 1]["previous"] if i + 1 < len(turns) else None
            held = pictures[i + 1]["held"]["keys"] if receipt else None
            replies[turn["frame"]] = dict(frame=turn["frame"], seconds=turn["seconds"], tool=tool, params=params,
                                         relay_ms=turn["relay_ms"], keys_at_request=picture["held"]["keys"],
                                         receipt=receipt, keys_at_delivery=held)
        self.replies[role] = replies
        return result


def describe(result, replies):
    # The first play can follow several seconds of identical pictures.
    presses = [row for row in replies.values() if row["tool"] == "press_key"]
    opening = presses[0] if presses and presses[0]["frame"] == 4 else None
    play = presses[1] if opening and len(presses) > 1 else None
    launched = bool(opening and opening["params"] == {"key": "Space", "hold_ms": 100}
                    and opening["receipt"]["ok"] and opening["keys_at_delivery"] == ["Space"])
    confirmed = bool(launched and play and play["receipt"] and play["receipt"]["ok"]
                     and play["keys_at_request"] == [] and play["keys_at_delivery"] == ["Space"])
    return dict(**practice["describe"](result), distinct=result[0]["distinct"], opening=opening,
                opening_confirmed=launched, first_play=play, confirmed_play=confirmed)


def measure_game(args, case, lock, judge, reader):
    audit = Audit(judge)
    results, card = practice["check_capture"](args, case, lock, audit, reader)
    comparison = practice["comparison"](results["parent"], results["candidate"])
    first = comparison["first_difference"]
    comparison["replies"] = None
    if first is not None:
        require(comparison["matched_pictures"] >= first + 4, "No camera through the first differing delivery")
        comparison["replies"] = {role: rows[first] for role, rows in audit.replies.items()}
        for row in comparison["replies"].values():
            require(row["receipt"] and row["receipt"]["frame"] == first + 4, "Missing delivery receipt")
    live = {role: describe(result, audit.replies[role]) for role, result in results.items()}
    comparison["matched_opening"] = all(row["opening_confirmed"] for row in live.values())
    delta = {s: live["candidate"]["scores"][s]["points"] - live["parent"]["scores"][s]["points"]
             for s in practice["HORIZONS"]}
    return dict(group=case["group"], exposure=case["exposure"], seed=case["seed"], order=case["order"],
                capture=digest(args.episodes / "games" / case["game"] / "capture.json"), archive=card["archive"],
                invalid=card["invalid"], live=live, comparison=comparison, candidate_minus_parent=delta)


def summarize(args, plan, lock, judge, reader):
    games = {}
    totals = dict(minutes=0, requests=0, receipts=0, pictures=0, invalid_attempts=0)
    counts = {s: dict(win=0, tie=0, loss=0) for s in practice["HORIZONS"]}
    for name in plan["names"]:
        row = measure_game(args, plan["games"][name], lock, judge, reader)
        games[name] = row
        totals["invalid_attempts"] += len(row["invalid"])
        for player in row["live"].values():
            totals["minutes"] += 1
            totals["requests"] += player["steps"]
            totals["receipts"] += player["receipts"]
            totals["pictures"] += player["pictures"]
        for s, delta in row["candidate_minus_parent"].items():
            counts[s]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
    targets = lock["targets"]
    passed = (counts["60"]["win"] >= targets["rematch_minimum_wins"]
              and counts["60"]["loss"] <= targets["rematch_maximum_losses"])
    return dict(registration=args.registration_sha, freeze=plan["freeze"], public_comment=plan["public_comment"],
                players={k: v["notebook"] for k, v in lock["players"].items()}, names=plan["names"], games=games,
                totals=totals, rematch_candidate_vs_parent=counts, targets=targets, rematch_target_met=passed)


def main():
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    for mode in ("capture", "summary", "check"):
        sub = modes.add_parser(mode, allow_abbrev=False)
        panel["arguments"](sub)
        sub.add_argument("registration_sha")
        sub.add_argument("episodes", type=lambda path: Path(path).resolve())
        if mode == "capture":
            sub.add_argument("game")
            sub.add_argument("--retry-invalid", action="store_true", help="Retain failed attempts and resume.")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    lock, judge = panel["prepare"](args)
    plan = pinned(args.output / "registration.json", args.registration_sha)
    expected = panel["register"](args, lock, plan["freeze"], plan["public_comment"])
    require(plan == expected, "Different registered games, wording or player order")
    from evidence import Recordings

    reader = Recordings(args.benchmarks)
    if args.mode == "capture":
        require(args.game in plan["names"], "Unregistered game")
        case = plan["games"][args.game]
        practice["capture"](args, case, lock, judge, reader)
        measure_game(args, case, lock, judge, reader)
        return
    report = summarize(args, plan, lock, judge, reader)
    path = args.episodes / "summary.json"
    if args.mode == "check":
        require(read(path) == report, "Camera regrade differs from the published summary")
    else:
        panel["save"](path, report)
    print(digest(path), report["rematch_candidate_vs_parent"], "target", report["rematch_target_met"], report["totals"])


if __name__ == "__main__":
    main()
