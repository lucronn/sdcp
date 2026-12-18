"""Archive a 200-second Linux game and compare it with the start of the full Mac trial."""

import gzip
import json
import math
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent


def pack(run, out):
    run, out = map(Path, (run, out))
    out.mkdir()
    facts = json.loads((run / "practice.json").read_bytes())
    ready = json.loads((run / "notebook/listening.json").read_bytes())
    [official] = json.loads((run / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ]
    assert facts["notebook_sha256"] == ready["notebook_sha256"]
    assert (
        facts["source_sha256"]
        == sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
    )
    rows = []
    for line in (run / "turns.jsonl").read_bytes().splitlines():
        r = json.loads(line)
        rows.append(
            {
                k: r.get(k)
                for k in (
                    "frame",
                    "image_sha256",
                    "tool",
                    "params",
                    "previous",
                    "hud",
                    "maze_tiles",
                )
            }
        )
    first = next(r for r in rows if r["maze_tiles"] and r["hud"])
    photo = (run / "opening" / f"{first['frame']:05d}.jpg").read_bytes()
    assert sha256(photo).hexdigest() == first["image_sha256"]
    (out / "opening.jpg").write_bytes(photo)
    record = dict(
        notebook=ready["notebook_sha256"],
        source=facts["source_sha256"],
        date=facts["practice_date"],
        requested_seconds=round(facts["minutes"] * 60),
        wall_capped_seconds=facts["wall_capped_s"],
        official=official,
        opening_frame=first["frame"],
        grid=facts["decision_grid"],
        rows=rows,
    )
    (out / "run.json.gz").write_bytes(
        gzip.compress(json.dumps(record, separators=(",", ":")).encode(), mtime=0)
    )
    (out / "submission.parquet").write_bytes((run / "submission.parquet").read_bytes())


def verify():
    import polars as pl

    sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
    from verify import accepted, read_picture

    folder = HERE / "linux-prefix"
    linux = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    mac = json.loads(gzip.decompress((HERE / "april-trial/run.json.gz").read_bytes()))
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert linux["notebook"] == mac["served"] == ids["candidate"]
    assert linux["source"] == mac["practice"]["source_sha256"] == ids["candidate_agent"]
    assert linux["date"] == mac["practice"]["practice_date"] == "2026-04-17"
    off, rows = linux["official"], linux["rows"]
    assert (
        off["status"],
        off["game_id"],
        off["seed"],
        off["steps"],
    ) == ("ok", "blarglike", mac["practice"]["seed"], len(rows))
    assert linux["requested_seconds"] == 200
    assert off["elapsed_s"] == linux["wall_capped_seconds"] < linux["requested_seconds"]
    by_frame = {t["frame"]: t for t in mac["turns"]}
    keys = set(range(4, math.ceil(off["elapsed_s"] * 20), 4))
    linux_frames = [r["frame"] for r in rows]
    assert linux_frames == sorted(set(linux_frames)) and keys.issuperset(linux_frames)
    missing = len(keys.difference(linux_frames))
    assert linux["grid"]["unobserved_points"] == missing
    first = next(t for t in rows if t["frame"] == linux["opening_frame"])
    photo = folder / "opening.jpg"
    assert sha256(photo.read_bytes()).hexdigest() == first["image_sha256"]
    layout, hud = read_picture(photo)
    assert (
        layout.replace("f", ".") == first["maze_tiles"].replace("f", ".")
        and hud == first["hud"]
    )
    common = [(r, by_frame[r["frame"]]) for r in rows if r["frame"] in by_frame]
    different = [
        a["frame"]
        for a, b in common
        if (a["tool"], a["params"]) != (b["tool"], b["params"])
    ]
    boards = [
        (a, b)
        for a, b in common
        if a["maze_tiles"] is not None and b.get("maze_tiles") is not None
    ]
    confirmed = sum(accepted(b, a) for a, b in zip(rows, rows[1:]))
    [parquet] = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert parquet["game_id"] == off["game_id"]
    return dict(
        requested_seconds=linux["requested_seconds"],
        wall_capped_seconds=linux["wall_capped_seconds"],
        game_seconds=off["elapsed_s"],
        linux_decisions=len(rows),
        linux_missing=missing,
        linux_action_errors=off["action_errors"],
        linux_dropped=off["dropped"],
        linux_receipts=confirmed,
        comparable_mac_frames=len(common),
        matching_actions=len(common) - len(different),
        first_different_action=different[0] if different else None,
        identical_jpegs=sum(a["image_sha256"] == b["image_sha256"] for a, b in common),
        comparable_boards=len(boards),
        matching_boards_and_hud=sum(
            a["maze_tiles"] == b["maze_tiles"] and a["hud"] == b["hud"]
            for a, b in boards
        ),
        raw_score=off["score"],
        gateway_score=parquet["score"],
    )


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "pack":
        pack(*sys.argv[2:])
    else:
        print(json.dumps(verify(), indent=2))
