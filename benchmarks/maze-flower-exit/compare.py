"""Check the registered comparisons on the maze board and select any fresh pairs."""
from argparse import ArgumentParser
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
COMMENT = 8238330426
REGISTRATION = "8e22718d826c3914549ef46aa0ecd2485d5afad0ad91ec8e9ebfdabdab930ed4"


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
        day = date(2033, 1, 1) + timedelta(days=(COMMENT + 89 * i) % 365)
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


def catch(rows, index, policy):
    """Require a pictured stationary gain on floor six before leaving or restarting."""
    for i in range(index + 1, len(rows)):
        row, previous = rows[i], rows[i - 1]
        hud, earlier = row.get("hud"), previous.get("hud")
        if row["key"] == "r" or hud and (hud["floor"] != policy["catch_floor"] or hud["battery"] == 0):
            break
        if not earlier or not hud or hud["nutrients"] == earlier["nutrients"]:
            continue
        player = row["maze_tiles"].index("@")
        if (previous["maze_tiles"].index("@") != player
                or hud["nutrients"] - earlier["nutrients"] != policy["food_gain"]
                or hud["battery"] - earlier["battery"] != policy["charge_gain"]):
            return None
        return dict(frame=row["frame"], seconds=row["seconds"], tile=player,
                    before=earlier, after=hud, image=row["image_sha256"])
    return None


def compare(bench, root):
    lock, audit = registered(bench, root)
    policy, players = lock["board"], lock["notebooks"]
    params = policy["day"], policy["salt"], policy["seconds"]
    ledger = audit["ledger"]
    prior, before = ledger(bench, bench / "maze-wall-waits", "pair3-trial", players["prior"], *params)
    assert prior["score"] == policy["prior_peak"] and not prior["missing"]
    result = dict(registration=REGISTRATION, comment=COMMENT, selected="parent", transfer=False,
                  runs=dict(prior=prior))
    for name in ("trial", "retry"):
        trial, after = ledger(bench, root, name, players["trial"], *params)
        result["runs"][name] = trial
        if not trial["missing"]:
            break
    if trial["missing"]:
        return dict(result, reason="incomplete clocks")
    assert trial["turns"] == policy["decisions"] and trial["receipts"] == policy["receipts"]
    change = fork(before, after)
    result["change"] = change
    if change != read(root / "probe-pair3-trial.json")["first"]:
        return dict(result, reason="live divergence differed from registration")
    index = change["same"]
    assert after[index]["hud"] == before[index]["hud"] == dict(floor=6, nutrients=9, battery=29, score=54)
    route = {}
    for role, rows in (("prior", before), ("trial", after)):
        arrival = audit["arrival"](rows, index, policy["arrival_floor"])
        route[role] = dict(catch=catch(rows, index, policy), arrival=arrival)
    result["route"] = route
    caught = route["trial"]["catch"]
    entry = route["trial"]["arrival"]
    gates = dict(catch=bool(caught), crossing=bool(entry and caught and entry["frame"] > caught["frame"]),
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
