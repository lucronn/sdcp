"""Reconcile the frozen maze comparison from published decisions and replay reports."""
from argparse import ArgumentParser
from collections import Counter
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


HERE = Path(__file__).resolve().parent
FREEZE = "ecd52e79216b424d67d92b5244d613f540b03cbc0a514e450f82fe600fb5614a"
COMMENT = 8237058669


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def registration(bench, root):
    assert digest(root / "freeze.json") == FREEZE
    lock = read(root / "freeze.json")
    for folder, section in ((bench, "helpers"), (HERE, "scripts"), (root, "reports")):
        for name, value in lock[section].items():
            assert digest(folder / name) == value, name
    players = lock["notebooks"]
    checks = root / "checks"
    report = read(checks / "qualification.json")
    assert report["parent"] == players["parent"]
    assert report["notebook"] == report["normal_rebuild"] == players["trial"]
    assert report["patch"] == lock["scripts"]["opening-timing.patch"]
    assert report["patch_builds"] == 2 and report["changed"] == ["agent.py"]
    assert report["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert sum(report["retained_road_tests"].values()) == 77
    assert report["language"]["candidate"]["matrix"] == 144
    for name, value in report["reports"].items():
        assert digest(checks / name) == value, name
    assert digest(checks / "commands.jsonl") == report["commands"]
    logs = list(map(json.loads, (checks / "commands.jsonl").read_bytes().splitlines()))
    assert len(logs) == 27 and all(log["exit"] == 0 for log in logs)
    tests = {}
    for role, pin in players.items():
        unit = read(root / f"{role}-unit.json")
        assert unit["notebook"] == pin
        tests[role] = dict(unit["reserve"], **unit["navigation"])
        assert len(tests[role]) == unit["cases"] == 69
    assert tests["parent"].keys() == tests["trial"].keys()
    changes = {k: [v, tests["trial"][k]] for k, v in tests["parent"].items() if v != tests["trial"][k]}
    assert changes == lock["controlled_changes"]
    capture = read(root / "capture.json")
    for key in ("sha256", "bytes"):
        assert capture["inline"][key] == capture["background"][key]
    return lock


def draw(lock):
    salt = lock["transfer"]["salt"].format(comment=COMMENT)
    pairs = []
    for i in range(lock["transfer"]["pairs"]):
        day = date(2032, 1, 1) + timedelta(days=(COMMENT + 89 * i) % 366)
        order = ["parent", "trial"]
        if i % 2:
            order.reverse()
        pairs.append(dict(day=day.isoformat(), salt=salt, order=order))
    return pairs


def ledger(bench, root, name, pin, day, salt, seconds):
    prior = bench / "maze-return-stairs"
    data = prior if name == "parent" else root
    folder = data / "records" / name
    report = read(data / (name + ".json"))
    inspect = run_path(str(prior / "audit.py"))["inspect_rows"]
    accepted = run_path(str(bench / "round-entry/stock-flight/score.py"))["accepted"]
    practice, rows, proof = inspect(folder, seconds, pin, accepted, archived=True)
    assert practice["practice_date"] == report["day"] == day
    assert practice["practice_seed_salt"] == salt
    assert practice["seed"] == report["seed"] == crc32(f"{salt}:blarglike".encode())
    assert report["seconds"] == seconds and report["notebook"] == pin
    assert practice["game"] == "blarglike" and report["opening"] == practice["opening_layout"]["images"]
    assert practice["agent_errors"] == practice["dropped"] == practice["refused"] == 0
    assert all(not row["previous"].get("refused") for row in rows)
    assert all(row["params"].get("key") == row["key"] for row in rows)
    assert Counter(row["tool"] for row in rows) == report["replies"]
    assert len(rows) == report["pictures"] == report["replayed"] == proof["pictures"]
    assert report["receipts"] == proof["receipts"] == len(rows) - 1
    assert report["missing"] == len(proof["missing_frames"])
    for filename, value in proof["files"].items():
        assert report["files"][filename] == value
    assert report["files"]["camera.json"] == digest(folder / "camera.json")
    camera = read(folder / "camera.json")
    assert camera["decisions"] == len(rows) and camera["jpeg_bytes"] == practice["frame_hashes"]["jpeg_bytes"]
    score = practice["practice_score"]
    assert score["evidence"] == "attempt_hud" and not score["lower_bound"]
    assert [a["peak"] for a in practice["maze_attempts"]] == report["attempts"]
    best = max((row for row in rows if row.get("hud")), key=lambda row: row["hud"]["score"])
    peak = report["peak"]
    assert peak == score["picture"] and peak["score"] == score["value"]
    assert peak["score"] == peak["floor"] * peak["nutrients"]
    assert peak["frame"] == best["frame"] and peak["sha256"] == best["image_sha256"] == digest(folder / "peak.jpg")
    assert all(peak[k] == v for k, v in best["hud"].items())
    if proof["missing_frames"]:
        assert not practice["practice_reference"]["complete"] and report["eligible"] is False
        assert proof["missing_frames"] == report["missing_frames"]
    else:
        assert practice["practice_reference"]["complete"] and len(rows) == seconds * 5 - 1
        assert report["errors"] == report["refused"] == report["dropped"] == 0
        assert report["normalized_practice"] == practice["practice_reference"]["comparisons"]["observed"]["normalized"]
    summary = dict(score=peak["score"], frame=peak["frame"], turns=len(rows), receipts=len(rows) - 1,
                   missing=proof["missing_frames"], max_ms=proof["relay_max_ms"],
                   report=digest(data / (name + ".json")))
    return summary, rows


def arrival(rows, index, floor):
    for i in range(index + 1, len(rows)):
        row = rows[i]
        hud = row.get("hud")
        if hud and hud["floor"] == floor:
            previous = rows[i - 1].get("hud")
            if not previous or previous["floor"] != floor - 1:
                return None
            assert hud["score"] == hud["floor"] * hud["nutrients"]
            return dict(frame=row["frame"], seconds=row["seconds"], **hud)
        if row.get("key") == "r":
            return None
    return None


def route_cost(rows, index, entry):
    """Describe the recorded leg after scoring. These observations do not select the player."""
    end = next(i for i in range(index + 1, len(rows)) if rows[i]["frame"] == entry["frame"])
    presses = [r for r in rows[index:end] if r["tool"] == "press_key"]
    landing = rows[end]
    pickups, blocked = [], []
    deltas = {"ArrowLeft": -1, "ArrowRight": 1, "ArrowUp": -30, "ArrowDown": 30}
    for step, result in zip(presses, presses[1:] + [landing], strict=True):
        board = step["maze_tiles"]
        start = board.index("@")
        dest = start + deltas[step["key"]]
        change = result["hud"]["battery"] - step["hud"]["battery"]
        if board[dest] == "b":
            assert change == 5 and result["maze_tiles"][dest] == "@"
            pickups.append(step["frame"])
        else:
            assert change == -1
        if board[dest] == "#":
            assert result["maze_tiles"][start] == "@"
            blocked.append(dict(frame=step["frame"], key=step["key"], tile=start, target=dest,
                                before=step["hud"]["battery"], after=result["hud"]["battery"],
                                observed=result["frame"]))
    initial = rows[index]["hud"]["battery"]
    assert initial + 6 * len(pickups) - len(presses) == entry["battery"]
    board = landing["maze_tiles"]
    origin, stairs = board.index("@"), board.index(">")
    distance = abs(origin // 30 - stairs // 30) + abs(origin % 30 - stairs % 30)
    return dict(initial=initial, presses=len(presses), pickups=pickups, blocked=blocked,
                remaining=entry["battery"], next_stairs_minimum_steps=distance)


def compare(bench, root, lock):
    policy = lock["board"]
    players = lock["notebooks"]
    params = policy["day"], policy["salt"], policy["seconds"]
    assert digest(bench / "maze-return-stairs/parent.json") == lock["reports"]["parent.json"]
    parent, before = ledger(bench, root, "parent", players["parent"], *params)
    assert parent["score"] == policy["prior_peak"] and not parent["missing"]
    reports = {"parent": parent}
    for name in ("trial", "retry"):
        challenger, after = ledger(bench, root, name, players["trial"], *params)
        reports[name] = challenger
        if not challenger["missing"]:
            break
    result = dict(registration=FREEZE, comment=COMMENT, runs=reports, selected="parent", transfer=False)
    if challenger["missing"]:
        return dict(result, reason="incomplete decision clocks")
    assert challenger["turns"] == policy["decisions"] and challenger["receipts"] == policy["receipts"]
    for index, (a, b) in enumerate(zip(before, after, strict=True)):
        if a["image_sha256"] != b["image_sha256"]:
            return dict(result, reason="different pictures before the changed request", frame=a["frame"])
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            break
    else:
        return dict(result, reason="matching decisions throughout")
    result["choice"] = dict(same_replies=index, frame=a["frame"], image=a["image_sha256"],
                            parent=a["params"], trial=b["params"])
    if (a["frame"] != policy["first_changed_frame"] or a["key"] != policy["old"]
            or b["key"] != policy["new"] or a["tool"] != b["tool"] or a["tool"] != "press_key"):
        return dict(result, reason="first change differed from registration")
    old = arrival(before, index, policy["arrival_floor"])
    new = arrival(after, index, policy["arrival_floor"])
    assert old and old["battery"] == 1 and old["nutrients"] == 17
    result["arrival"] = dict(parent=old, trial=new)
    gates = dict(charge=bool(new and new["battery"] - old["battery"] >= policy["minimum_charge_gain"]),
                 nutrients=bool(new and new["nutrients"] >= policy["minimum_nutrients"]),
                 peak=challenger["score"] >= policy["minimum_peak"])
    result["gates"] = gates
    result["transfer"] = all(gates.values())
    if new:
        result["route_cost"] = dict(parent=route_cost(before, index, old), trial=route_cost(after, index, new))
    if result["transfer"]:
        result["pairs"] = draw(lock)
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("bench", type=Path)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    settings = registration(args.bench, args.root)
    print(json.dumps(compare(args.bench, args.root, settings), indent=2, allow_nan=False))
