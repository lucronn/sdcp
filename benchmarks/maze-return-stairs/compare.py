"""Recheck the published maze scores, matched views and registered selection."""

import json
import sys
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit import checked_rows, digest, inspect_rows, read
from returns import opportunities, positions

FREEZE = "928ce950d9c51f41f5002d5b29ed3130474fdad2a5ed18fec94c26ff17d9e3a8"


def qualified(root, plan):
    for name, pin in plan["scripts"].items():
        assert digest(HERE / name) == pin, name
    checks = root / "checks"
    assert digest(checks / "qualification.json") == plan["checks"]
    report = read(checks / "qualification.json")
    assert report["parent"] == plan["notebooks"]["parent"]
    assert report["notebook"] == report["normal_rebuild"] == plan["notebooks"]["trial"]
    assert report["patch"] == plan["scripts"]["return.patch"]
    assert report["commands"] == digest(checks / "commands.jsonl")
    logs = list(map(json.loads, (checks / "commands.jsonl").read_bytes().splitlines()))
    assert len(logs) == 27 and all(row["exit"] == 0 for row in logs)
    for name, pin in report["reports"].items():
        assert digest(checks / name) == pin, name

    tests = []
    for side, pin in plan["notebooks"].items():
        unit = read(root / f"{side}-final-unit.json")
        assert unit["notebook"] == pin
        assert len(unit["decisions"]) == unit["cases"] == plan["decision_checks"]
        tests.append(unit["decisions"])
    old, new = tests
    assert old.keys() == new.keys()
    assert {k: [old[k], new[k]] for k in old if new[k] != old[k]} == plan["changed"]


def arm(root, name, pin, day, seconds, plan, rules, accepted):
    from splits import normalize

    replay = read(root / f"{name}.json")
    folder = root / "records" / name
    reader = checked_rows if name == "parent" else inspect_rows
    practice, rows, proof = reader(folder, seconds, pin, accepted, archived=True)
    for filename, value in proof["files"].items():
        assert value == replay["files"][filename], filename
    assert digest(folder / "camera.json") == replay["files"]["camera.json"]
    assert practice["game"] == "blarglike" and replay["notebook"] == pin
    assert practice["practice_date"] == replay["day"] == day
    assert practice["practice_seed_salt"] == plan["discovery"]["salt"]
    assert practice["seed"] == replay["seed"] == plan["discovery"]["seed"]
    assert replay["seconds"] == seconds and practice["opening_layout"]["images"] == replay["opening"]
    if name == "parent":
        assert replay["errors"] == replay["refused"] == replay["dropped"] == plan["gate"]["errors"]
        assert replay["missing"] == plan["gate"]["missing"]
    else:
        assert not practice["practice_reference"]["complete"] and replay["eligible"] is False
        assert proof["missing_frames"] == replay["missing_frames"]
        assert replay["missing"] == len(proof["missing_frames"]) > plan["gate"]["missing"]
    assert len(rows) == replay["replayed"] == replay["pictures"]
    assert replay["receipts"] == len(rows) - 1
    attempts = practice["maze_attempts"]
    events = opportunities(rows, attempts)
    assert events == read(root / f"{name}-returns.json")
    assert [a["peak"] for a in attempts] == replay["attempts"]
    peak = replay["peak"]
    assert peak == practice["practice_score"]["picture"] == max(replay["attempts"], key=lambda a: a["score"])
    best = max((r for r in rows if r.get("hud")), key=lambda r: r["hud"]["score"])
    assert best["frame"] == peak["frame"]
    assert best["image_sha256"] == peak["sha256"] == digest(folder / "peak.jpg")
    assert all(peak[k] == v for k, v in best["hud"].items())
    assert peak["score"] == peak["floor"] * peak["nutrients"]
    observed = practice["practice_reference"]["comparisons"]["observed"]
    assert normalize(peak["score"], rules) == observed["normalized"]
    if name == "parent":
        assert replay["normalized_practice"] == observed["normalized"]
    return rows, events, replay


def arrived(rows, event):
    # The decision after a press still shows the old room. Locate the first
    # subsequent decision that actually shows the player on the next floor.
    start = event["frame"] // 4 - 1
    floor = event["hud"]["floor"]
    for i in range(start + 1, min(start + 7, len(rows))):
        row = rows[i]
        if not row.get("maze_tiles") or row["hud"]["floor"] != floor + 1:
            continue
        assert row["maze_tiles"].index("@") == event["stairs"]
        assert rows[i - 2]["key"] == event["stair_key"] and rows[i - 1]["tool"] == "skip"
        keys = [r["key"] for r in rows[start:i] if r["key"]]
        return {
            "frame": row["frame"],
            "seconds": row["seconds"],
            "keys": keys,
            "hud": row["hud"],
            "picture": row["image_sha256"],
        }
    return None


def compare_prefix(parent, initial, rule):
    old, old_events, control = parent
    new, new_events, trial = initial
    assert control["opening"] == trial["opening"]
    prefix = trial["missing_frames"][0] // 4 - 1
    common = list(zip(old[:prefix], new[:prefix], strict=True))
    assert all(a["frame"] == b["frame"] for a, b in common)
    turn = next(a["frame"] for a, b in common if (a["tool"], a["params"]) != (b["tool"], b["params"]))
    pixels = next(a["frame"] for a, b in common if a["image_sha256"] != b["image_sha256"])
    assert turn == rule["frame"] < pixels
    changes = []
    for event in old_events:
        if not event["repeats"] or event["frame"] // 4 > prefix:
            continue
        actual = next(e for e in new_events if e["frame"] == event["frame"])
        assert event["key"] == rule["changed_from"] and event["stair_key"] == rule["changed_to"]
        assert actual == dict(event, key=rule["changed_to"], repeats=False)
        first = arrived(old, event)
        second = arrived(new, actual)
        assert first["hud"]["floor"] == second["hud"]["floor"] == rule["floor"]
        delta = second["hud"]["battery"] - first["hud"]["battery"]
        assert delta == rule["entry_delta"] and first["frame"] <= prefix * 4
        changes.append(
            {
                "decision": event,
                "parent_arrival": first,
                "trial_arrival": second,
                "saved": delta,
                "seconds_earlier": (first["frame"] - second["frame"]) / 20,
            }
        )

    # Locate where the two players first agree again on position and counters
    # after the final observed shortcut. Verify the complete paid return.
    start = changes[-1]["parent_arrival"]["frame"] // 4 - 1
    for i in range(start, prefix):
        a, b = common[i]
        if (
            a.get("maze_tiles")
            and b.get("maze_tiles")
            and a["hud"] == b["hud"]
            and a["maze_tiles"].index("@") == b["maze_tiles"].index("@")
        ):
            break
    else:
        raise ValueError("no matching position and counters before the gap")
    home, away = positions(new[i - 4 : i + 1])
    assert home == a["maze_tiles"].index("@") and b["hud"]["floor"] == rule["floor"]
    spent = {
        "frame": b["frame"],
        "player": home,
        "neighbor": away,
        "hud": b["hud"],
        "start": new[i - 4]["hud"],
        "keys": [new[i - 4]["key"], new[i - 2]["key"]],
    }
    assert control["peak"]["frame"] <= prefix * 4 and trial["peak"]["frame"] <= prefix * 4
    return {
        "uninterrupted_decisions": prefix,
        "first_changed_reply": turn,
        "first_changed_picture": pixels,
        "stairs": changes,
        "later_return": spent,
        "same_peak_image": control["peak"]["sha256"] == trial["peak"]["sha256"],
    }


def calibration_checks(bench, root):
    calibration = bench / "public-calibration"
    receipts = read(calibration / "receipts.json")
    totals = {"games": 0, "pictures": 0, "receipts": 0}
    for name in ("ranked", "challenger"):
        audit = read(root / f"{name}-check.json")
        path = calibration / f"{name}.json"
        assert audit["panel"] == digest(path)
        panel = read(path)
        assert receipts.keys() == audit["games"].keys() == panel["games"].keys()
        for game, proof in audit["games"].items():
            (trace,) = [
                entry
                for entry in receipts[game]["attempts"].values()
                if entry.get("notebook") == panel["notebook"]
            ]
            assert trace["digest"] == proof["files"]["practice.json"]
            assert trace["trace"] == proof["files"]["turns.jsonl"]
            assert trace["turns"] == proof["pictures"] == proof["receipts"] + 1 == 2999
            assert proof["missing_frames"] == [] and proof["status"] == "ok"
            assert trace["input_timeouts"] == proof["input_timeouts"] == 0
            totals["games"] += 1
            totals["pictures"] += proof["pictures"]
            totals["receipts"] += proof["receipts"]
    return totals


def select(bench, root):
    sys.path.insert(0, str(bench / "public-calibration"))
    from measurements import measure
    from score import estimate, ranked_runs

    assert digest(root / "freeze.json") == FREEZE
    plan = read(root / "freeze.json")
    qualified(root, plan)
    rules = read(bench / "practice-score-references/organizer.json")["scoring"]
    accepted = run_path(str(bench / "round-entry/stock-flight/score.py"))["accepted"]
    records = {}
    results = {}
    for name in ("parent", "initial", "retry"):
        pin = plan["notebooks"]["parent" if name == "parent" else "trial"]
        records[name] = arm(
            root,
            name,
            pin,
            plan["discovery"]["day"],
            plan["clock"]["seconds"],
            plan,
            rules["blarglike"],
            accepted,
        )
        replay = records[name][2]
        results[name] = {
            "replayed": replay["replayed"],
            "receipts": replay["receipts"],
            "missing": replay["missing"],
            "peak_seen": replay["peak"]["score"],
            "attempts": [a["score"] for a in replay["attempts"]],
        }
        if name == "parent":
            continue
        # Demand a rejection for this game at ingestion, before averaging any samples.
        try:
            measure([root / "records" / name / "practice.json"], rules)
        except ValueError as error:
            assert str(error) == "blarglike: incomplete or incompatible practice run", error
        else:
            raise ValueError("partial run entered the scorer")
    observed = compare_prefix(records["parent"], records["initial"], plan["discovery"])
    assert all(results[name]["missing"] > plan["gate"]["missing"] for name in ("initial", "retry"))
    history = read(bench / "public-calibration/history.json")
    anchors = ranked_runs(bench, history, rules)
    forecast = estimate(read(bench / "round-entry/monochrome/sample.json"), anchors, rules)
    assert forecast == read(bench / "public-calibration/r50.json")
    assert forecast["candidate"]["notebook"] == plan["notebooks"]["parent"]
    return {
        "freeze": FREEZE,
        "calibration_checks": calibration_checks(bench, root),
        "runs": results,
        "before_first_gap": observed,
        "eligible_challenger_runs": 0,
        "trial_score": None,
        "trial_estimate": None,
        "fresh_boards_tested": 0,
        "selected": plan["notebooks"]["parent"],
        "reason": "Both trial clocks missed decisions",
        "selected_public_estimate": forecast["estimate"],
        "confidence": forecast["confidence"],
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("bench", type=Path)
    cli.add_argument("evidence", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("run python -I -B with assertions enabled")
    args = cli.parse_args()
    print(json.dumps(select(args.bench.resolve(), args.evidence.resolve()), indent=2, allow_nan=False))
