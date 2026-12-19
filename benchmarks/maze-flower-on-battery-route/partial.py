"""Verify a Linux episode that the ordinary organizer stopped at its wall limit."""

import gzip
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
pictures = run_path(str(HERE.parent / "maze-next-floor/compare.py"))


def read_capped(folder, day, notebook, agent):
    game = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    facts = game["practice"]
    (official,) = game["official"]
    duration = official["elapsed_s"]
    assert (
        0
        < duration
        == facts["game_s"]
        == facts["wall_capped_s"]
        == official["wall_capped_s"]
        < 600
    )
    assert (game["served"], facts["notebook_sha256"], facts["source_sha256"]) == (
        notebook,
        notebook,
        agent,
    )
    assert (
        facts["practice_date"] == day
        and facts["game"] == official["game_id"] == "blarglike"
    )
    assert official["status"] == "ok" and facts["seed"] == official["seed"]
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [
        facts["gateway_row"]
    ]
    assert facts["raw_score"] == official["score"]
    turns = game["turns"]
    frames = [r["frame"] for r in turns]
    assert (
        frames == sorted(set(frames))
        and len(frames) == facts["steps"] == official["steps"]
    )
    assert frames[0] >= 4 and frames[-1] <= round(duration * 20) + 1
    assert all(
        r["frame"] % 4 == 0
        and r["frame"] / 20 == r["seconds"]
        and r["fps"] == 20
        and r["grid_frames"] == 4
        and len(bytes.fromhex(r["image_sha256"])) == 32
        for r in turns
    )
    missing = sorted(set(range(frames[0], frames[-1] + 1, 4)) - set(frames))
    assert len(missing) == facts["decision_grid"]["unobserved_points"]
    replies = official["cadence_stats"]["replies"]
    assert len(frames) - replies in (0, 1)
    bad = [
        r["frame"]
        for prev, r in zip(turns, turns[1:])
        if not pictures["accepted"](r, prev)
    ]
    errors = {k: facts[k] for k in ("agent_errors", "dropped", "refused")}
    assert errors["agent_errors"] == sum(bool(r.get("agent_error")) for r in turns)
    errors.update(
        official_errors=official["action_errors"],
        official_drops=official["dropped"],
        replaced=official["cadence_stats"]["replaced"],
    )
    row_by_frame = {r["frame"]: r for r in turns}
    deadlines = []
    accounted = []
    for gap in facts["decision_grid"]["gap_receipts"]:
        start, end = gap["issued_frame"], gap["next_frame"]
        skipped = list(range(start + 4, end, 4))
        ack = row_by_frame[end]["previous"]
        assert gap["received_frame"] == ack["received_frame"]
        assert gap["wall_latency_s"] == ack["wall_latency_s"]
        assert gap["wall_clock_only"] + gap["already_rendered"] + gap[
            "unresolved"
        ] == len(skipped)
        deadlines.append(
            {
                "after_frame": start,
                "missing": skipped,
                "wall_clock_only": gap["wall_clock_only"],
                "wall_limit_ms_range": gap["wall_limit_ms_range"],
                "acknowledgement_ms": round(1000 * ack["wall_latency_s"]),
                "relay_ms": row_by_frame[start]["relay_ms"],
            }
        )
        accounted.extend(skipped)
    assert accounted == missing
    best = facts["displayed_peak"]
    assert best == json.loads((folder / "best.json").read_bytes())
    row = row_by_frame[best["frame"]]
    digest = row["image_sha256"]
    path = folder / "pictures" / (digest + ".jpg")
    assert (
        sha256(path.read_bytes()).hexdigest() == digest
        and row["seconds"] == best["seconds"]
    )
    with Image.open(path) as image:
        hud = pictures["counters"](image.convert("RGB"))
    assert hud == row["hud"] == {k: best[k] for k in pictures["FIELDS"]}
    assert (
        hud["floor"] * hud["nutrients"]
        == hud["score"]
        == max(r["hud"]["score"] for r in turns if r.get("hud"))
    )
    opening = json.loads((folder / "opening.json").read_bytes())
    board, _ = pictures["read_picture"](
        folder / "pictures" / (opening["images"][0] + ".jpg")
    )
    peak = dict(
        peak=hud["score"],
        peak_floor=hud["floor"],
        peak_nutrients=hud["nutrients"],
        peak_picture=digest,
    )
    return dict(
        notebook=notebook,
        peak=hud["score"],
        best=peak,
        attempts=None,
        raw_score=official["score"],
        gateway_score=facts["gateway_row"]["score"],
        seed=official["seed"],
        clean=False,
        errors=errors,
        bad_receipts=bad,
        gap_timing=deadlines,
        opening_layout=sha256(board.encode()).hexdigest(),
    ), turns
