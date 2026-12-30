"""Capture the registered practice minutes or remeasure all scores from the original camera archives."""
from argparse import ArgumentParser
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
panel = run_path(str(HERE / "panel.py"))
digest, read, require, save = (panel[name] for name in ("digest", "read", "require", "save"))
HORIZONS = ("30", "60")


def encoded(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def checked_plan(args):
    lock, pool, prior, originals, judge = panel["prepare"](args)
    plan = panel["pinned"](args.output / "registration.json", args.registration_sha)
    require(panel["pinned"](args.output / "freeze.json", plan["freeze"]) == lock, "Wrong freeze")
    deck = panel["checked_deck"](args.benchmarks, args.deck)
    expected = panel["register"](lock, pool, prior, originals, plan["freeze"], plan["public_comment"],
                                 deck, digest(args.deck))
    require(expected == plan, "Registration differs from the frozen draw or wording")
    return plan, lock, judge


def physical(move):
    tool, params = move
    if tool == "press_key":
        return [tool, dict({"hold_ms": 100}, **params)]
    return move


def comparison(left, right):
    from regrade import prefix

    a, before, m1 = left
    b, after, m2 = right
    a1, a2 = list(map(physical, m1)), list(map(physical, m2))
    result = prefix((a, before, a1), (b, after, a2))
    first = result["first_difference"]
    exact = next((i*4 for i, (x, y) in enumerate(zip(m1, m2, strict=True), 1) if x != y), None)
    different_picture = next((i for i, (x, y) in enumerate(zip(before, after, strict=True), 1) if x != y), None)
    if first is None:
        require(a["scores"] == b["scores"], "Identical pictures produced different scores")
    return dict(**result, first_exact_difference=exact, first_different_picture=different_picture,
                left_action=None if first is None else a1[first//4-1],
                right_action=None if first is None else a2[first//4-1])


def capture_card(case, pin, failures, results):
    return dict(registration=pin, game=case["game"], exposure=case["exposure"], source=case["source"],
                seed=case["seed"], seconds=case["seconds"], order=case["order"],
                controls=case["registry"]["controls"], description=case["registry"]["description"],
                invalid=failures, players={r: results[r][0] for r in case["order"]},
                physical_actions_sha256={r: encoded(list(map(physical, results[r][2]))) for r in case["order"]},
                comparison=comparison(results["parent"], results["candidate"]) if case["exposure"] == "fresh" else None)


def restored(reader, path, archive, roles, judge, cases, players, expected):
    require(digest(path) == archive["sha256"] and path.stat().st_size == archive["bytes"]
            and len(roles) == archive["roles"], "Changed archive")
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        require(reader.restore(path, roles, root) == archive["pictures"], "Wrong JPEG reference count")
        results = {}
        for role, case in cases.items():
            result = judge.measure(root / role, case, role, players[role])
            card = result[0]
            require(card == expected[role], f"Restored {case['game']} {role} differs from its original card")
            require((card["steps"], card["receipts"], card["pictures"]) == (299, 298, 1196),
                    "Incomplete real-time minute")
            results[role] = result
    return results


def check_capture(args, case, lock, judge, reader):
    root = args.episodes / "games" / case["game"]
    recorded = read(root / "capture.json")
    roles = case["order"]
    require(set(recorded["players"]) == set(roles), "Wrong players")
    results = restored(reader, root / "pictures.tar.xz", recorded["archive"], roles, judge,
                       {r: case for r in roles}, lock["players"], recorded["players"])
    require(dict(capture_card(case, args.registration_sha, recorded["invalid"], results),
                 archive=recorded["archive"]) == recorded, "Different capture card")
    return results, recorded


def capture(args, case, lock, judge, reader):
    from match import play

    args.scratch = args.episodes / "scratch"
    work = args.scratch / case["game"]
    work.mkdir(parents=True, exist_ok=True)
    with (work / "capture.lock").open("a") as handle, TemporaryDirectory() as tmp:
        flock(handle, LOCK_EX | LOCK_NB)
        save(work / "inputs.json", dict(registration=args.registration_sha, case=case))
        output = args.episodes / "games" / case["game"]
        if output.exists():
            check_capture(args, case, lock, judge, reader)
            print("Already archived and regraded", case["game"], flush=True)
            return
        args.books = Path(tmp)
        for role in case["order"]:
            (args.books / f"{role}.ipynb").symlink_to(getattr(args, role))
        failures, folders, results = [], {}, {}
        for role in case["order"]:
            folders[role], results[role] = play(args, judge, case, role, lock["players"][role], failures)
        card = capture_card(case, args.registration_sha, failures, results)
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as tmp:
            stage = Path(tmp) / "complete"
            stage.mkdir()
            card["archive"] = reader.pack(folders, stage / "pictures.tar.xz")
            save(stage / "capture.json", card)
            stage.rename(output)
        print("Archived", case["game"], card["archive"], flush=True)


def familiar_references(args, name, lock, original_case, judge, reader):
    root = args.benchmarks / "round-entry/restart-phrases/transfer"
    item = root / "games" / name
    source = lock["familiar_sources"][name]
    old = panel["pinned"](item / "result.json", source["result"])
    require(old["archive"]["sha256"] == source["archive"] and
            old["registration"] == panel["HISTORY"]["restart-phrases/transfer"], "Wrong historical run")
    roles = ("r33", "usual")
    players = {r: dict(notebook=old["players"][r]["notebook"],
                       modules={"agent.py": old["players"][r]["agent"]}) for r in roles}
    cases = {"r33": original_case, "usual": dict(original_case,
             registry=dict(original_case["registry"], controls=original_case["usual_controls"]))}
    return restored(reader, item / "pictures.tar.xz", old["archive"], old["order"], judge,
                    cases, players, old["players"])


def describe(result):
    card = result[0]
    return dict(notebook=card["notebook"], steps=card["steps"], receipts=card["receipts"],
                pictures=card["pictures"], calls=card["calls"], first_action=card["first_action"],
                relay_ms=card["relay_ms"], scores=card["scores"])


def summarize(args, plan, lock, judge, reader):
    games = {}
    counts = {s: dict(win=0, tie=0, loss=0) for s in HORIZONS}
    totals = dict(minutes=0, requests=0, receipts=0, pictures=0, invalid_attempts=0)
    for name in plan["names"]:
        case = plan["games"][name]
        live, card = check_capture(args, case, lock, judge, reader)
        row = dict(group=case["group"], exposure=case["exposure"], seed=case["seed"], order=case["order"],
                   capture=digest(args.episodes / "games" / name / "capture.json"), archive=card["archive"],
                   invalid=card["invalid"], live={role: describe(value) for role, value in live.items()})
        candidate = live["candidate"]
        totals["minutes"] += len(live)
        totals["invalid_attempts"] += len(card["invalid"])
        totals["requests"] += sum(v[0]["steps"] for v in live.values())
        totals["receipts"] += sum(v[0]["receipts"] for v in live.values())
        totals["pictures"] += sum(v[0]["pictures"] for v in live.values())
        if case["exposure"] == "fresh":
            row["comparison"] = card["comparison"]
            row["candidate_minus_parent"] = {}
            for s in HORIZONS:
                delta = candidate[0]["scores"][s]["points"] - live["parent"][0]["scores"][s]["points"]
                row["candidate_minus_parent"][s] = delta
                counts[s]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
        else:
            previous = familiar_references(args, name, lock, case, judge, reader)
            row["previous_source"] = lock["familiar_sources"][name]
            row["previous"] = {role: describe(value) for role, value in previous.items()}
            row["previous_to_live"] = {role: comparison(value, candidate) for role, value in previous.items()}
        games[name] = row
    targets = {k: v for k, v in lock["targets"].items() if k.startswith("fresh_")}
    passed = counts["60"]["win"] >= targets["fresh_minimum_wins"] and counts["60"]["loss"] <= targets["fresh_maximum_losses"]
    return dict(registration=args.registration_sha, freeze=plan["freeze"], public_comment=plan["public_comment"],
                deck=plan["deck"], players={k: v["notebook"] for k, v in lock["players"].items()},
                names=plan["names"], fresh=plan["fresh"], games=games, totals=totals,
                fresh_candidate_vs_parent=counts, targets=targets, fresh_target_met=passed)


def main():
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("capture", "summary", "check"):
        sub = modes.add_parser(mode)
        panel["arguments"](sub)
        sub.add_argument("registration_sha")
        for arg in ("deck", "episodes"):
            sub.add_argument(arg, type=lambda v: Path(v).resolve())
        if mode == "capture":
            sub.add_argument("game")
            sub.add_argument("--retry-invalid", action="store_true", help="Retain failed attempts and resume.")
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    plan, lock, judge = checked_plan(args)
    from evidence import Recordings
    reader = Recordings(args.benchmarks)
    if args.mode == "capture":
        require(args.game in plan["names"], "Unregistered game")
        capture(args, plan["games"][args.game], lock, judge, reader)
        return
    result = summarize(args, plan, lock, judge, reader)
    target = args.episodes / "summary.json"
    if args.mode == "check":
        require(read(target) == result, "Different independent summary")
    else:
        save(target, result)
    print(digest(target), result["fresh_candidate_vs_parent"], "target", result["fresh_target_met"], result["totals"])


if __name__ == "__main__":
    main()
