"""Reconcile the returned Kaggle version with the released four-game circuit and long maze camera."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
sys.path.insert(0, str(BENCH / "submission-output/kaggle-save"))
from recheck_circuit import compare
from practice import verify_save

sys.path.insert(0, str(HERE.parents[1]))
from outcomes import clean_receipt, ledger, read, save
from camera_stream import frame_at, frames


def clock(folder, notebook, agent, seconds=200):
    p = read(folder / "practice.json")
    (native,) = read(folder / "gga_run_details.json")["per_game_results"]
    (score_row,) = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert p["game"] == native["game_id"] == score_row["game_id"] == "blarglike"
    assert p["notebook_sha256"] == notebook and p["source_sha256"] == agent
    assert p["practice_date"] == "2035-11-12" and p["seed"] == native["seed"]
    assert p["game_s"] == native["elapsed_s"] == seconds and native["status"] == "ok"
    assert p["steps"] == native["steps"] == native["cadence_stats"]["replies"] == seconds*5-1
    assert native["picture_stats"]["drawn"] == seconds*20 and p["wall_capped_s"] is None
    assert p["agent_errors"] == p["refused"] == p["dropped"] == 0
    assert not any(native["cadence_stats"][k] for k in ("refused","dropped","replaced","relaunches","reloads"))
    assert p["gateway_row"] == score_row and p["raw_score"] == native["score"]
    pictured = p["practice_score"]
    best = pictured["picture"]
    rows = ledger(folder)
    picture = folder / best["image"]
    raw = picture.read_bytes() if picture.is_file() else frame_at(folder/"decisions.zst", rows, best["frame"])[1]
    assert sha256(raw).hexdigest() == best["sha256"]
    assert [r["frame"] for r in rows] == list(range(4, seconds*20, 4))
    assert all(clean_receipt(b, a) for a, b in zip(rows, rows[1:]))
    peak = max((r for r in rows if r.get("hud")), key=lambda r: r["hud"]["score"])
    assert (peak["hud"]["score"],peak["frame"],peak["image_sha256"]) == (pictured["value"],best["frame"],best["sha256"])
    return p, rows


def maze_compare(released, returned, manifest, hosted, witness_dir, *, seconds=200, expected_peak=192):
    left, record = clock(released,manifest["notebook"],manifest["agent"],seconds)
    right, played = clock(returned,hosted["returned_sha256"],manifest["agent"],seconds)
    assert left["seed"] == right["seed"]
    old = frames(released / "decisions.zst", record)
    new = frames(returned / "decisions.zst", played)
    photos = controls = confirmations = byte_count = 0
    changed_acks = []
    evidence = {}
    witness_dir.mkdir(parents=True, exist_ok=True)
    for (a, original), (b, saved) in zip(old, new, strict=True):
        assert a["frame"] == b["frame"]
        photos += original == saved
        byte_count += len(saved)
        controls += (a["tool"], a["params"]) == (b["tool"], b["params"])
        if b["previous"]:
            fields = ("tool","frame","received_frame","run_frame","ok")
            if all(a["previous"].get(k) == b["previous"].get(k) for k in fields):
                confirmations += 1
            else:
                changed_acks.append(b["frame"])
        if b["frame"] in (3832,3836,3840,right["practice_score"]["picture"]["frame"]):
            assert b["hud"] and b["image_sha256"] == sha256(saved).hexdigest()
            cells = b.get("maze_tiles") or b["maze_scene"]["cells"]
            evidence[b["frame"]] = b, cells
            (witness_dir / f"{b['frame']}.jpg").write_bytes(saved)
    before, cells = evidence[3832]
    ack, _ = evidence[3836]
    after, landed = evidence[3840]
    start, dest = cells.index("@"), landed.index("@")
    fork = dict(frame=before["frame"], seconds=before["seconds"], jpeg=before["image_sha256"],
                action=[before["tool"],before["params"]], origin=start, target=dest,
                adjacent_tile=cells[dest], before=before["hud"], acknowledgment=ack["previous"],
                landing_frame=after["frame"], landing_seconds=after["seconds"],
                landing_jpeg=after["image_sha256"], after=after["hud"])
    accepted = (before["tool"] == "press_key" and before["params"] == {"key":"ArrowRight"}
                and ack["tool"] == "skip" and ack["params"] == {} and clean_receipt(ack,before)
                and clean_receipt(after,ack) and dest == start+1 and dest//30 == start//30
                and cells[dest] == "b" and before["hud"]["battery"] == 1 and after["hud"]["battery"] == 6
                and all(before["hud"][k] == after["hud"][k] for k in ("floor","score","nutrients")))
    peak = right["practice_score"]["value"]
    return dict(seed=right["seed"], seconds=right["game_s"], decisions=len(played),
                matching_actions=controls, identical_original_jpegs=photos, bytes_compared=byte_count,
                matching_acknowledgments=confirmations, differing_ack_frames=changed_acks,
                peak=peak, fork=fork, accepted_pickup=accepted, organizer_row=right["gateway_row"],
                clean=True, passed=controls == photos == len(record) and peak == left["practice_score"]["value"] == expected_peak and accepted)


def roster_passed(roster):
    return all(r["installed"] == r["trial"] and r["trial"]["clean"] and r["drawn"] == [600,600]
                    and r["matching_controls"] == r["matching_pictures"] == r["trial"]["turns"] == 149
                    for r in roster.values())


def verify(original, fetched, baseline_roster, baseline_maze, work, evidence):
    package, hosted = verify_save(original, fetched)
    roster = compare(package, hosted, baseline_roster, work / "stock/records/current")
    maze = maze_compare(baseline_maze, work / "maze", package, hosted, evidence / "pictures")
    report = dict(release=read(HERE.parent/"candidate.json")["release"], version=hosted["version"],
                  original=package["notebook"], returned=hosted["returned_sha256"],
                  roster=roster, maze=maze, passed=roster_passed(roster) and maze["passed"])
    save(evidence/"rehearsal.json",report)
    return report


if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    for name in ("original","fetched","baseline_roster","baseline_maze","work","evidence"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    result=verify(*(p.resolve() for p in (args.original,args.fetched,args.baseline_roster,args.baseline_maze,args.work,args.evidence)))
    print(result["passed"],result["maze"]["matching_actions"],result["maze"]["identical_original_jpegs"],result["maze"]["peak"])
    raise SystemExit(0 if result["passed"] else 1)
