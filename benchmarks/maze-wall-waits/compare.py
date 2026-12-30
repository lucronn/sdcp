"""Check the registered comparisons on the maze board and select any fresh pairs."""
from argparse import ArgumentParser
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
COMMENT = 8237553413
REGISTRATION = "3db99b1b517d97cf4fa17e6293e528f3786fa8e9fcfe30eafd60f513481c3b34"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def registered(bench, root):
    assert digest(root / "freeze.json") == REGISTRATION
    lock = read(root / "freeze.json")
    for section, base in (("scripts", HERE), ("helpers", bench), ("reports", root)):
        for name, expected in lock[section].items():
            assert digest(base / name) == expected, name
    assert run_path(str(HERE / "register.py"))["freeze"](bench, root) == lock
    audit = run_path(str(bench / "maze-retry-charge/compare.py"))
    return lock, audit


def draw(lock):
    salt = lock["transfer"]["salt"].format(comment=COMMENT)
    pairs = []
    for i in range(lock["transfer"]["pairs"]):
        day = date(2032, 1, 1) + timedelta(days=(COMMENT + 89 * i) % 366)
        order = ["parent", "trial"] if i % 2 == 0 else ["trial", "parent"]
        pairs.append(dict(day=day.isoformat(), salt=salt, order=order))
    return pairs


def fork(before, after):
    for i, (a, b) in enumerate(zip(before, after, strict=True)):
        if a["frame"] != b["frame"] or a["image_sha256"] != b["image_sha256"]:
            return dict(picture_mismatch=a["frame"])
        old, new = [a["tool"], a["params"]], [b["tool"], b["params"]]
        if old != new:
            return dict(same=i, frame=a["frame"], image=a["image_sha256"], original=old, candidate=new)
    return None


def leg(rows, start, arrival):
    if not arrival:
        return None
    stop = arrival["frame"] // 4 - 1
    moves = [r for r in rows[start:stop] if r["tool"] == "press_key"]
    origin, next_step = rows[start], rows[start + 2]
    return dict(presses=len(moves), key=origin["key"], from_tile=origin["maze_tiles"].index("@"),
                to_tile=next_step["maze_tiles"].index("@"), observed=next_step["frame"],
                charge_before=origin["hud"]["battery"], charge_after=next_step["hud"]["battery"],
                entry=arrival)


def compare(bench, root):
    lock, audit = registered(bench, root)
    policy, players = lock["board"], lock["notebooks"]
    params = policy["day"], policy["salt"], policy["seconds"]
    ledger = audit["ledger"]
    parent, original = ledger(bench, root, "parent", players["parent"], *params)
    prior, before = ledger(bench, bench / "maze-retry-charge", "trial", players["prior"], *params)
    assert parent["score"] == prior["score"] == policy["prior_peak"]
    assert not parent["missing"] and not prior["missing"]
    result = dict(registration=REGISTRATION, comment=COMMENT, selected="parent", transfer=False,
                  runs=dict(parent=parent, prior=prior))
    for name in ("trial", "retry"):
        trial, after = ledger(bench, root, name, players["trial"], *params)
        result["runs"][name] = trial
        if not trial["missing"]:
            break
    if trial["missing"]:
        return dict(result, reason="incomplete clocks")
    assert trial["turns"] == policy["decisions"] and trial["receipts"] == policy["receipts"]
    changes = dict(parent=fork(original, after), previous=fork(before, after))
    result["changes"] = changes
    for role, change in changes.items():
        if change != read(root / f"fork-{role}.json")["first"]:
            return dict(result, reason=f"divergence against {role} differed from registration")
    wall = changes["previous"]["same"]
    arrival = audit["arrival"]
    floor = policy["arrival_floor"]
    old = arrival(before, wall, floor)
    new = arrival(after, wall, floor)
    assert old and old["battery"] == policy["prior_charge"]
    result["route"] = dict(prior=leg(before, wall, old), trial=leg(after, wall, new))
    gates = dict(charge=bool(new and new["battery"] >= policy["minimum_charge"]),
                 nutrients=bool(new and new["nutrients"] >= policy["minimum_nutrients"]),
                 peak=trial["score"] >= policy["minimum_peak"])
    result["gates"] = gates
    result["transfer"] = all(gates.values())
    if result["transfer"]:
        result["pairs"] = draw(lock)
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("bench", type=Path)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    print(json.dumps(compare(args.bench, args.root), indent=2, allow_nan=False))
