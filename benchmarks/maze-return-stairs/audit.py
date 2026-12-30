"""Audit decisions and deliveries from live sample folders or published records."""

import gzip
import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inspect_rows(path, seconds, pin, accepted, *, archived):
    practice = read(path / "practice.json")
    (native,) = read(path / "gga_run_details.json")["per_game_results"]
    cadence, render = native["cadence_stats"], native["render_stats"]
    assert native["game_id"] == practice["game"] and native["seed"] == practice["seed"]
    assert native["status"] == "ok" and render["wall_capped_s"] is None
    assert native["elapsed_s"] == render["game_s"] == practice["game_s"] == seconds
    assert practice["notebook_sha256"] == pin
    assert native["action_errors"] == native["dropped"] == render["input_timeouts"] == 0
    assert all(cadence[key] == 0 for key in ("refused", "dropped", "replaced", "reloads", "relaunches"))
    raw = (
        gzip.decompress((path / "turns.jsonl.gz").read_bytes())
        if archived
        else (path / "turns.jsonl").read_bytes()
    )
    rows = list(map(json.loads, raw.splitlines()))
    assert native["steps"] == cadence["replies"] == practice["steps"] == len(rows)
    frames = [r["frame"] for r in rows]
    schedule = set(range(4, seconds * 20, 4))
    assert frames == sorted(set(frames)) and set(frames) <= schedule
    missing = sorted(schedule.difference(frames))
    assert len(missing) == practice["decision_grid"]["unobserved_points"]
    assert rows[0]["previous"] == {}
    for i, row in enumerate(rows):
        frame = row["frame"]
        assert row["seconds"] == frame / 20
        assert (row["fps"], row["grid_frames"]) == (20, 4)
        assert len(bytes.fromhex(row["image_sha256"])) == 32 and "agent_error" not in row
        if i:
            previous = rows[i - 1]
            assert accepted(previous, row), (practice["game"], frame)
            if frame > previous["frame"] + 4:
                assert row["previous"]["received_frame"] >= previous["frame"] + 4
    assert practice["frame_hashes"] == {
        "frames": len(rows),
        "jpeg_bytes": sum(r["image_bytes"] for r in rows),
    }
    files = {name: digest(path / name) for name in ("practice.json", "gga_run_details.json")}
    files["turns.jsonl"] = sha256(raw).hexdigest()
    proof = {
        "missing_frames": missing,
        "pictures": len(rows),
        "receipts": len(rows) - 1,
        "input_timeouts": render["input_timeouts"],
        "status": native["status"],
        "relay_max_ms": max(row["relay_ms"] for row in rows),
        "files": files,
    }
    return practice, rows, proof


def checked_rows(path, seconds, pin, accepted, *, archived):
    practice, rows, proof = inspect_rows(path, seconds, pin, accepted, archived=archived)
    if proof["missing_frames"] or not practice["practice_reference"]["complete"]:
        raise ValueError(f"{practice['game']}: incomplete decision record")
    return practice, rows, proof


def check_panel(bench, release, panel_path, paths, *, archived):
    sys.path.insert(0, str(bench / "public-calibration"))
    from measurements import measure

    rules = read(bench / "practice-score-references/organizer.json")["scoring"]
    manifest = read(release / "build.json")
    panel = measure([path / "practice.json" for path in paths], rules)
    assert panel == read(panel_path) and panel["seconds"] == 600
    assert panel["notebook"] == manifest["notebook"]
    accepted = run_path(str(bench / "round-entry/stock-flight/score.py"))["accepted"]
    proofs = {}
    for path in paths:
        practice, _, proof = checked_rows(path, 600, manifest["notebook"], accepted, archived=archived)
        assert practice["source_sha256"] == manifest["files"]["agent.py"]
        if not archived:
            for name, pin in manifest["files"].items():
                assert digest(path / "notebook" / name) == pin, name
        proofs[practice["game"]] = proof
    return {"panel": digest(panel_path), "games": proofs}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("bench", "release", "panel"):
        cli.add_argument(field, type=Path)
    cli.add_argument("games", type=Path, nargs=4)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("run python -I -B with assertions enabled")
    args = cli.parse_args()
    result = check_panel(args.bench, args.release, args.panel, args.games, archived=False)
    print(json.dumps(result, indent=2, sort_keys=True))
