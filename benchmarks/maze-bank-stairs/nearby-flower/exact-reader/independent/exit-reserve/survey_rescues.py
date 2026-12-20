"""Check a proposed chase exception against observed arrows from five installed-player games."""
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

from build import PARENT
from qualify import ACTIVE
from replay_prefix import load_player

HERE = Path(__file__).resolve().parent
CHECKS = run_path(str(HERE.parent / "late-return/verify_run.py"))


def classify(agent, row):
    cells, hud = row.get("maze_tiles"), row.get("hud")
    key = row.get("key")
    if (not cells or len(cells) != 600 or not hud or not 2 <= hud["battery"] <= 24
            or hud["score"] != hud["floor"] * hud["nutrients"] or set(cells) - set("#.@bf>")
            or cells.count("@") != 1 or cells.count(">") != 1 or cells.count("b") > 5
            or "f" not in cells or row["tool"] != "press_key"
            or key not in ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown")):
        return None
    at, stairs, charge = cells.index("@"), cells.index(">"), hud["battery"]
    walls = tuple(c == "#" for c in cells)
    neighbors = agent.dungeon_passages(walls)[at]
    if any(cells[dest] in "bf>" for dest, _ in neighbors):
        return None
    flowers = [i for i, c in enumerate(cells) if c == "f"]
    if all(abs(f // 30 - at // 30) + abs(f % 30 - at % 30) > 9 for f in flowers):
        return None
    batteries = tuple(i for i, c in enumerate(cells) if c == "b")
    reserve, first, refill = agent.dungeon_charge_plan(walls, batteries, at, stairs, charge)
    if first is None or first == key or not 2 <= reserve <= 14:
        return None
    dest = next((i for i, arrow in neighbors if arrow == key), at)
    after, _, _ = agent.dungeon_charge_plan(walls, batteries, dest, stairs, charge - 1)
    if after > 0:
        return None
    actual = agent.rescue_flower(list(cells), at, stairs, charge, {}, minimum_chance=.55)
    if actual != key or agent.viable_rescue_step(list(cells), walls, batteries, at, stairs, charge, reserve, first, actual) != first:
        return None
    blocked = tuple(2 if i == stairs else int(c == "#") for i, c in enumerate(cells))
    _, chance = agent.flower_intercept_board(blocked)
    within_two, within_three = [max(chance(dest, flower, depth) for flower in flowers) for depth in (2, 3)]
    return dict(reserve=reserve, after=after, exit_arrow=first, affordable_battery=refill is not None,
                within_two=round(within_two, 4), within_three=round(within_three, 4),
                allow=within_two > 0 or (refill is None and within_three > 0))


def outcome(rows, i):
    starting = rows[i]["hud"]
    arrows = 0
    fifth = None
    for before, after in pairwise(rows[i:]):
        if after["frame"] != before["frame"] + 4 or not CHECKS["receipt"](after, before):
            return dict(outcome="unverified", arrows=arrows, frame=after["frame"])
        if before["tool"] == "press_key" and (before.get("key") or "").startswith("Arrow"):
            if arrows == 5:
                return dict(outcome="unverified", arrows=arrows, frame=before["frame"])
            arrows += 1
            if arrows == 5:
                fifth = before.get("hud") or {}
        hud = after.get("hud")
        if not hud or hud["score"] != hud["floor"] * hud["nutrients"]:
            continue
        result = None
        if hud["floor"] != starting["floor"]:
            result = "new floor"
        elif hud["nutrients"] > starting["nutrients"]:
            result = "food"
        elif hud["battery"] == 0:
            result = "depletion"
        elif fifth and hud["battery"] != fifth.get("battery"):
            result = "no food in five arrows"
        if result:
            return dict(outcome=result, arrows=arrows, frame=after["frame"])
    return dict(outcome="unverified", arrows=arrows)


def survey(book, official, runtime):
    assert sha256(book.read_bytes()).hexdigest() == PARENT
    agent = load_player(book, official, runtime)
    bench = HERE.parents[4]
    root = HERE.parents[3] / "qualification/mac"
    records = {}
    paths = [HERE.parent / f"mac/{day}-selected.tar.xz" for day in ("november", "june")]
    paths.extend(root / f"{day}-selected.tar.xz" for day in ("october", "february"))
    paths.append(bench / "maze-flower-on-battery-route/current-notebook/mac/2026-07-23-selected.tar.xz")
    for path in paths:
        with tarfile.open(path) as tape:
            run = json.load(tape.extractfile("practice.json"))
            rows = list(map(json.loads, tape.extractfile("turns.jsonl")))
        assert run["notebook_sha256"] == ACTIVE and run["game_s"] == 600 and run["steps"] == len(rows)
        date = run["practice_date"]
        cases = []
        for life in run["maze_attempts"]:
            start = life["opening"]["frame"]
            stop = (life["depletion"] or {}).get("frame", rows[-1]["frame"])
            turns = [r for r in rows if start <= r["frame"] <= stop]
            floors = set()
            for i, (r, following) in enumerate(pairwise(turns)):
                floor = (r.get("hud") or {}).get("floor")
                if floor in floors or not CHECKS["receipt"](following, r) or following["frame"] != r["frame"] + 4:
                    continue
                comparison = classify(agent, r)
                if comparison is None:
                    continue
                floors.add(floor)
                cases.append(dict(life=life["ordinal"], floor=floor, frame=r["frame"], picture=r["image_sha256"],
                                  arrow=r["key"], model=comparison, observed=outcome(turns, i)))
        records[date] = dict(archive_sha256=sha256(path.read_bytes()).hexdigest(), cases=cases)
    known = {r["picture"] for r in json.loads((HERE / "three-chases.json").read_bytes()).values()}
    by_picture = {}
    for game in records.values():
        for case in game["cases"]:
            by_picture.setdefault((case["picture"], case["arrow"]), []).append(case)
    totals = {"previously_examined": Counter(), "other_pictures": Counter()}
    for (picture, _), repeats in by_picture.items():
        observed = {case["observed"]["outcome"] for case in repeats}
        allowed = {case["model"]["allow"] for case in repeats}
        group = totals["previously_examined" if picture in known else "other_pictures"]
        if len(allowed) != 1 or len(observed) != 1:
            group["conflicting repeats"] += 1
        else:
            prefix = "allow" if allowed.pop() else "retain exit"
            group[prefix + " / " + observed.pop()] += 1
    return dict(games=records, unique_pictures_and_arrows=len(by_picture),
                totals={k:dict(sorted(v.items())) for k,v in totals.items()})


if __name__ == "__main__":
    print(json.dumps(survey(*(Path(arg).resolve() for arg in sys.argv[1:])), indent=2))
