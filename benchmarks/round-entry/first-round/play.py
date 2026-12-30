"""Capture both players live or recompute the four pairs from original organizer recordings."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image, ImageChops


HERE = Path(__file__).resolve().parent
panel = run_path(str(HERE / "panel.py"))
digest, pinned, read, require = (panel[key] for key in ("digest", "pinned", "read", "require"))
practice = run_path(str(HERE.parent / "round-instructions/play.py"))


def motion(folder, views, start, stop):
    """Report the changed picture numbers in (start, stop], independently of the player."""
    changed = []
    prior = None
    for frame in range(start, stop + 1):
        with Image.open(folder / "pictures" / (views[frame - 1] + ".jpg")) as picture:
            picture.draft("L", (160, 100))
            view = picture.convert("L").resize((160, 100), Image.Resampling.BOX)
        if prior is not None and sum(ImageChops.difference(prior, view).histogram()[16:]) >= 3:
            changed.append(frame)
        prior = view
    return changed


def actions(folder, views, moves):
    """Use the validated following receipt for each press. A final reply can lack one."""
    turns = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    pictures = read(folder / "pictures.json")
    presses = [i for i, (tool, _) in enumerate(moves) if tool == "press_key"]

    def describe(i):
        params = practice["physical"](moves[i])[1]
        receipt = turns[i + 1]["previous"] if i + 1 < len(turns) else None
        held = pictures[i + 1]["held"]["keys"] if receipt else None
        return dict(frame=turns[i]["frame"], seconds=turns[i]["seconds"], params=params,
                    relay_ms=turns[i]["relay_ms"], keys_at_request=pictures[i]["held"]["keys"],
                    receipt=receipt, keys_at_delivery=held)

    opening = describe(0) if 0 in presses else None
    next_press = next((i for i in presses if i > 0), None)
    play = describe(next_press) if next_press is not None else None
    launched = bool(opening and opening["params"] == {"key": "Space", "hold_ms": 100}
                    and opening["receipt"]["ok"] and opening["keys_at_delivery"] == ["Space"])
    stop = min(20, play["frame"]) if play else 20
    response = motion(folder, views, 8, stop) if launched else []
    current = motion(folder, views, play["frame"] - 4, play["frame"]) if play else []
    supported = bool(launched and play and play["receipt"] and play["receipt"]["ok"]
                     and play["keys_at_request"] == [] and play["keys_at_delivery"] == ["Space"]
                     and len(response) >= 2 and current)
    return dict(opening=opening, opening_confirmed=launched, first_play=play,
                motion_after_delivery=response, motion_at_first_play=current, confirmed_play=supported)


class Audit:
    """Read onset evidence while the shared referee has each restored camera open."""

    def __init__(self, judge):
        self.judge = judge
        self.actions = {}

    def measure(self, folder, case, role, player):
        result = self.judge.measure(folder, case, role, player)
        self.actions[role] = actions(folder, result[1], result[2])
        return result


def summarize(args, plan, lock, judge, reader):
    games = {}
    totals = dict(minutes=0, requests=0, receipts=0, pictures=0, invalid_attempts=0)
    counts = {group: {s: dict(win=0, tie=0, loss=0) for s in practice["HORIZONS"]} for group in ("known", "fresh")}
    for name in plan["names"]:
        case = plan["games"][name]
        audit = Audit(judge)
        results, card = practice["check_capture"](args, case, lock, audit, reader)
        comparison = practice["comparison"](results["parent"], results["candidate"])
        comparison["matched_opening"] = all(row["opening_confirmed"] for row in audit.actions.values())
        totals["invalid_attempts"] += len(card["invalid"])
        live = {}
        for role, result in results.items():
            player = result[0]
            live[role] = dict(**practice["describe"](result), distinct=player["distinct"], **audit.actions[role])
            totals["minutes"] += 1
            totals["requests"] += player["steps"]
            totals["receipts"] += player["receipts"]
            totals["pictures"] += player["pictures"]
        delta = {}
        for s in practice["HORIZONS"]:
            difference = live["candidate"]["scores"][s]["points"] - live["parent"]["scores"][s]["points"]
            delta[s] = difference
            counts[case["exposure"]][s]["win" if difference > 0 else "loss" if difference < 0 else "tie"] += 1
        games[name] = dict(group=case["group"], exposure=case["exposure"], seed=case["seed"], order=case["order"],
                           capture=digest(args.episodes / "games" / name / "capture.json"), archive=card["archive"],
                           invalid=card["invalid"], live=live, comparison=comparison, candidate_minus_parent=delta)
    targets = lock["targets"]
    fresh = counts["fresh"]["60"]
    passed = fresh["win"] >= targets["fresh_minimum_wins"] and fresh["loss"] <= targets["fresh_maximum_losses"]
    return dict(registration=args.registration_sha, freeze=plan["freeze"], public_comment=plan["public_comment"],
                players={k: v["notebook"] for k, v in lock["players"].items()}, names=plan["names"],
                known=plan["known"], fresh=plan["fresh"], games=games, totals=totals,
                known_candidate_vs_parent=counts["known"], fresh_candidate_vs_parent=counts["fresh"],
                targets=targets, fresh_target_met=passed)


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
    lock, pool, originals, judge = panel["prepare"](args)
    plan = pinned(args.output / "registration.json", args.registration_sha)
    expected = panel["register"](args, lock, pool, originals, plan["freeze"], plan["public_comment"])
    require(plan == expected, "Different registered games, wording or player order")

    from evidence import Recordings

    reader = Recordings(args.benchmarks)
    if args.mode == "capture":
        require(args.game in plan["names"], "Unregistered game")
        practice["capture"](args, plan["games"][args.game], lock, judge, reader)
        return
    report = summarize(args, plan, lock, judge, reader)
    path = args.episodes / "summary.json"
    if args.mode == "check":
        require(read(path) == report, "Camera regrade differs from the published summary")
    else:
        panel["save"](path, report)
    print(digest(path), report["fresh_candidate_vs_parent"], "target", report["fresh_target_met"], report["totals"])


if __name__ == "__main__":
    main()
