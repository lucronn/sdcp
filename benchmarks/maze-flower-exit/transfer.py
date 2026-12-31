"""Require verified held-out wins plus clean sample controls before changing releases."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


check = run_path(str(Path(__file__).with_name("compare.py")))
read, digest = check["read"], check["digest"]


def settled_ledger(bench, root, name, pin, day, salt, seconds):
    prior = bench / "maze-return-stairs"
    data = root
    folder = data / "records" / name
    report = read(data / (name + ".json"))
    inspect = run_path(str(prior / "audit.py"))["inspect_rows"]
    accepted = run_path(str(bench / "round-entry/stock-flight/score.py"))["accepted"]
    practice, rows, proof = inspect(folder, seconds, pin, accepted, archived=True)
    assert practice["practice_date"] == report["day"] == day
    assert practice["practice_seed_salt"] == salt
    assert practice["seed"] == report["seed"] == crc32(f"{salt}:blarglike".encode())
    assert report["seconds"] == seconds and report["notebook"] == pin
    assert practice["game"] == "blarglike" and practice["opening_layout"] is None
    layout = run_path(str(Path(__file__).with_name("settled.py")))["layout"](bench, rows)
    pair = report["settled"]
    assert all(pair[k] == v for k, v in layout.items()) and pair["pictured_date"] == day
    assert pair["images"] == report["opening"]
    start = layout["frames"][0] // 4 - 1
    assert start >= 2 and rows[start - 2]["key"] == pair["request"]
    assert rows[start - 1]["image_sha256"] == pair["pre_move"]
    assert rows[start - 1]["tool"] == "skip"
    assert rows[start]["maze_tiles"] == rows[start + 1]["maze_tiles"]
    assert all(row["hud"] == dict(floor=1, nutrients=1, battery=49, score=1) for row in rows[start:start + 2])
    assert not proof["missing_frames"]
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


def inspect_run(bench, root, audit, name, pin, day, salt, seconds):
    folder = root / "records" / name
    report = read(root / (name + ".json"))
    inspect = settled_ledger if "settled" in report else audit["ledger"]
    summary, rows = inspect(bench, root, name, pin, day, salt, seconds)
    native, = read(folder / "gga_run_details.json")["per_game_results"]
    if "first_attempt" in native:
        assert native["first_attempt"]["status"] != "ok" and not native.get("crashed_twice")
        assert native["status"] == "ok" and read(folder / "practice.json")["evidence_directory"] == "retry"
        proof = read(folder / "interrupted.json")
        raw = gzip.decompress((folder / "interrupted.jsonl.gz").read_bytes())
        interrupted = list(map(json.loads, raw.splitlines()))
        assert sha256(raw).hexdigest() == proof["interrupted"]
        assert proof["complete"] == report["files"]["turns.jsonl"]
        assert proof["extracted"] == report["files"]["decisions.zst"]
        assert proof["native"] == report["files"]["gga_run_details.json"]
        assert proof["first"] == len(interrupted) and proof["last_frame"] == interrupted[-1]["frame"]
        assert proof["retry"] == len(rows)
        run_path(str(Path(__file__).with_name("recover.py")))["verify_prefix"](bench, interrupted, rows)
        summary["interrupted_prefix"] = len(interrupted)
    return summary, rows


def select(bench, root):
    discovery = check["compare"](bench, root)
    assert discovery == read(root / "discovery.json") and discovery["transfer"]
    lock, audit = check["registered"](bench, root)
    policy = lock["transfer"]
    samples = run_path(str(bench / "maze-wall-waits/transfer.py"))["samples"]
    circuit = samples(bench, root, lock["notebooks"]["trial"], policy["samples"])
    pairs, layouts = [], set()
    for i, entry in enumerate(discovery["pairs"]):
        runs, rows = {}, {}
        pair = dict(entry, runs=runs)
        for role in entry["order"]:
            name = f"pair{i}-{role}"
            for attempt in (name, name + "-retry"):
                summary, turns = inspect_run(bench, root, audit, attempt, lock["notebooks"][role],
                                             entry["day"], entry["salt"], policy["seconds"])
                runs[attempt] = summary
                if "interrupted_prefix" in summary:
                    assert attempt == name and not summary["missing"]
                if not summary["missing"]:
                    assert summary["turns"] == policy["decisions"] and summary["receipts"] == policy["receipts"]
                    rows[role] = turns
                    pair[role] = summary["score"]
                    break
        if len(rows) == 2:
            change = check["fork"](rows["parent"], rows["trial"])
            assert not change or "picture_mismatch" not in change
            pair["first_change"] = change
            pair["delta"] = pair["trial"] - pair["parent"]
            pictured = next(row for row in rows["parent"] if row.get("maze_tiles"))
            layout = "".join("#" if cell == "#" else "." for cell in pictured["maze_tiles"])
            layouts.add(layout)
        pairs.append(pair)
    deltas = [p["delta"] for p in pairs if "delta" in p]
    wins = sum(delta > 0 for delta in deltas)
    losses = sum(delta < 0 for delta in deltas)
    ties = deltas.count(0)
    passed = (len(deltas) == len(layouts) == policy["pairs"] and circuit["passed"]
              and wins >= policy["wins"] and losses <= policy["losses"])
    chosen = "trial" if passed else "parent"
    return dict(discovery=digest(root / "discovery.json"), samples=circuit, pairs=pairs,
                layouts=len(layouts), wins=wins, losses=losses, ties=ties, selected=chosen,
                notebook=lock["notebooks"][chosen])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("bench", type=Path)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    print(json.dumps(select(args.bench, args.root), indent=2, allow_nan=False))
