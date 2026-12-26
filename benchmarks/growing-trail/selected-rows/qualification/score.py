"""Verify consecutive Snake controls and count food from the original camera pixels."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen

import polars as pl
from circuit import ARROWS, DATE, MIXED, PINS, ROOMS, SALT, SELECTED, SIZE, TRAIL, layout_html, read, write
sys.path[:0] = [str(TRAIL), str(MIXED)]
from episode_view import view
from measure_trail import measure_run
from turns import measure as photographed_turns

def inspect(base, role, name, identity, native, saved, session):
    keys, brief = ROOMS[name]
    with view(base, name, native, saved) as single:
        files = {key:(single / key).read_bytes() for key in (
            "practice.json", "turns.jsonl", "pictures.json", "gga_run_details.json", "submission.parquet")}
        for jpeg in (single / "pictures").glob("*.jpg"):
            files["pictures/" + jpeg.name] = jpeg.read_bytes()
    run = json.loads(files["practice.json"])
    assert run["practice_seed_salt"] == SALT and run["source_sha256"] == identity["agent"]
    assert run["notebook_sha256"] == identity["notebook"] and session["checked"] == run["steps"]
    assert not native["action_errors"] and not native["dropped"]
    files["served.json"] = json.dumps({"agent":identity["agent"], "notebook":identity["notebook"]}).encode()
    description = read(TRAIL / "protocol.json")["description"]
    score = measure_run(files, identity["notebook"], name, SIZE, DATE.isoformat(), 30, description, brief, False)
    rows = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    times = {round(t*20):key for packet in json.loads(files["pictures.json"]) for t,key in packet["recent"]}
    actions = {r["frame"]:[r["tool"], r["params"]] for r in rows}
    turns = photographed_turns(files, key_to_arrow=dict(zip(keys, ARROWS, strict=True)))
    for e in turns["examples"]:
        e["physical_key"] = actions[e["frame"]][1]["key"]
    presses = Counter(r["params"]["key"] for r in rows if r["tool"] == "press_key")
    score.update(pictured_turns=turns, presses=dict(presses), missing_decisions=sorted(set(range(4,600,4))-actions.keys()))
    return score, actions, times

def measure(root, asset=None):
    kit = root / "kit"
    registry = read(kit / "games.json")["games"]
    protocol = read(TRAIL / "protocol.json")
    original_file = asset or kit / "assets/field.html"
    if original_file.is_file():
        original = original_file.read_bytes()
    else:
        with urlopen(protocol["asset_url"], timeout=30) as response:
            original = response.read()
    assert sha256(original).hexdigest() == protocol["asset_sha256"]
    hashes = read(kit / "fixture-hashes.json")
    assert hashes["field.html"] == protocol["asset_sha256"]
    assert list(registry) == list(ROOMS)
    for name,(keys,brief) in ROOMS.items():
        g = registry[name]
        assert not g["published"] and g["controls"] == brief and g["viewport"] == SIZE
        assert hashes[g["entry"]] == sha256(layout_html(original, keys)).hexdigest()

    results, readings = {}, {}
    for role,pin in PINS.items():
        base = root / role
        sessions = read(base / "episode-camera.json")
        identity = read((SELECTED if role == "selected" else Path(__file__).resolve().parents[1]) / "package.json")
        listener = read(base / "notebook/listening.json")
        assert identity["notebook"] == read(pin)["notebook"] == listener["notebook_sha256"]
        assert [r["game"] for r in sessions] == list(ROOMS)
        assert all(r["listener"] == {k:listener[k] for k in ("pid","port","notebook_sha256")} for r in sessions)
        assert all(not r["published"] and not r["first_action"] and r["first_frame"] == 4 for r in sessions)
        officials = read(base / "gga_run_details.json")["per_game_results"]
        saved = {r["game_id"]:r for r in pl.read_parquet(base / "submission.parquet").to_dicts()}
        games = {}
        for name, session, native in zip(ROOMS, sessions, officials, strict=True):
            assert native["game_id"] == name
            row, actions, camera = inspect(base, role, name, identity, native, saved[name], session)
            games[name] = row
            readings[role,name] = actions, camera
        results[role] = dict(listener=sessions[0]["listener"], games=games)

    prior, trial = (results[r]["games"] for r in PINS)
    assert all(prior[name]["seed"] == trial[name]["seed"] and prior[name]["opening"] == trial[name]["opening"] for name in ROOMS)
    older, newer = (readings[r,"field-a"] for r in PINS)
    def compare(left, right):
        diff = sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))
        return dict(total=len(left.keys() | right.keys()), differences=len(diff), first=diff[0] if diff else None)
    ordinary = {k:compare(a,b) for k,a,b in zip(("actions","frames"), older, newer, strict=True)}
    keys_ok = all(set(trial[name]["actions"]) <= {"press_key","skip"} and set(trial[name]["presses"]).issubset(keys) and trial[name]["pictured_turns"]["verified_turns"] > 0
                  for name,(keys,_) in ROOMS.items())
    pickups_ok = all(trial[n]["pickups"] >= prior[n]["pickups"] + 3 for n in ("field-b", "field-c"))
    complete = all(row["turns"] == 149 and row["pictures"] == 596 and not row["missing_decisions"]
                   for row in trial.values())
    passed = complete and keys_ok and pickups_ok and all(s["differences"] == 0 for s in ordinary.values())
    return dict(players=results, ordinary=ordinary, correct_keys=keys_ok, increased_pickups=pickups_ok, complete=complete, passed=passed)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("report", type=Path)
    p.add_argument("--asset", type=Path, help="Pinned original Snake HTML for offline verification")
    a = p.parse_args()
    result = measure(a.root, a.asset)
    write(a.report, result)
    print({role:[g["pickups"] for g in row["games"].values()] for role,row in result["players"].items()})
    print("Registered criteria", result["passed"])
