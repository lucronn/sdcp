"""Check the April 17 first-attempt replay with its partial readings retained or withheld."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
TOOLS = run_path(str(HERE.parent / "measure.py"))


def verify_ablation():
    qualification = HERE.parents[1]
    test = json.loads((qualification / "stair-ablation.json").read_bytes())
    ids = TOOLS["QUAL"]["SCHEDULE"]["identities"]()
    assert test["tested_notebook"] == ids["candidate"] and test["date"] == "2026-04-17"
    counts = {}
    for role, trace in test["ledgers"].items():
        with tarfile.open(qualification / f"april-17-{role}.tar.xz") as game:
            rows = {r["frame"]: r for r in map(json.loads, game.extractfile("turns.jsonl"))}
            served = json.load(game.extractfile("served.json"))
        assert trace["ledger_notebook"] == served["notebook"] == ids[role]
        for mode, run in trace["modes"].items():
            matched = run["matching_turns"]
            assert run["controls_sha256"] == TOOLS["transcript"](rows, matched)
            if run["status"] == "matched":
                assert matched == len(rows) == 2999
            else:
                assert run["status"] == "different_action" and run["frame"] == (matched + 1) * 4
                row = rows[run["frame"]]
                assert run["replayed"] != run["recorded"] == [row["tool"], row["params"]]
            counts.setdefault(role, {})[mode] = matched
    assert counts["parent"]["stair_override_bypassed"] == counts["candidate"]["frozen"] == 2999
    assert counts["parent"]["frozen"] == counts["candidate"]["stair_override_bypassed"] == 466
    return counts


def check():
    name = "april-17-candidate"
    summary, rows, files, job = TOOLS["read_game"](name, HERE.parents[1], "2026-04-17")
    full, withheld = [json.loads((HERE / file).read_bytes()) for file in ("replay.json", "withheld.json")]
    for rec in (full, withheld):
        assert rec["notebook"] == job["notebook"]
        assert rec["controls_sha256"] == TOOLS["transcript"](rows, rec["matching_turns"])
    inventory = json.loads((HERE / "jpeg-inventory.json").read_bytes())[name]
    for file, blob in files.items():
        if file.endswith(".jpg"):
            assert inventory[file] == dict(sha256=sha256(blob).hexdigest(), bytes=len(blob))
    opening = TOOLS["openings"](rows)
    assert all(inventory[f"opening/{f:05}.jpg"]["sha256"] == h for f, h in opening.items())
    TOOLS["verify_opening_images"](HERE / "opening-images.tar.xz", set(opening.values()))
    partials = [r for r in rows.values() if "maze_scene" in r]
    assert all(("maze_scene" in r) == (r["seconds"] > 12 and r["maze_tiles"] is None) for r in rows.values())
    assert withheld["status"] == "unavailable_scene" and withheld["frame"] == (withheld["matching_turns"] + 1) * 4
    stopped = rows[withheld["frame"]]
    assert withheld["image"] == stopped["image_sha256"] and "maze_scene" in stopped
    assert all(v["sha256"] != withheld["image"] for v in inventory.values())
    last_read = full["frame"] if full["status"] == "different_action" else full["matching_turns"] * 4
    used = [r for r in partials if r["frame"] <= last_read]
    assert len(used) == full["partial_readings_used"]
    sizes = [len(TOOLS["compact"](r)) - len(TOOLS["compact"]({k: v for k, v in r.items() if k != "maze_scene"}))
             for r in partials]
    return dict(date=job["date"], notebook=job["notebook"], first_attempt_peak=summary["peak"]["score"],
                delivered=len(rows), first_missing_without=withheld["frame"], matching_without=withheld["matching_turns"],
                matching_with=full["matching_turns"], replay_status=full["status"], replay_failure_frame=full.get("frame"),
                partial_turns=len(partials), partial_turns_with_zero_charge=sum((r.get("hud") or {}).get("battery") == 0 for r in partials),
                added_json_bytes=sum(sizes), largest_partial_bytes=max(sizes), original_opening_turns=len(opening),
                stair_rule_matching_controls=verify_ablation(),
                passed=summary["full_and_clean"] and full["status"] == "matched" and full["matching_turns"] == len(rows))


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
