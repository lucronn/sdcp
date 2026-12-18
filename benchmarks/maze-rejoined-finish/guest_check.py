"""Pack the Linux diagnostic and reconcile its pictures and actions with the Mac practice."""

import gzip
import json
import sys
from pathlib import Path
from hashlib import sha256

HERE = Path(__file__).resolve().parent


def pack(source, dest):
    sys.path.insert(0, str(HERE.parent / "maze-harvest-memory"))
    from prefix import pack as initial

    initial(source, dest)
    data = json.loads(gzip.decompress((dest / "run.json.gz").read_bytes()))
    rows = {r["frame"]: r for r in data["rows"]}
    log = source / "finish.jsonl"
    results = (
        [json.loads(l) for l in log.read_bytes().splitlines()] if log.is_file() else []
    )
    (dest / "finish.json").write_text(json.dumps(results, indent=2) + "\n")
    frames = {3660, 3676, 1380, 1396}
    for e in results:
        f, s, end = e["frame"], e["source"], e["source_end"]
        frames.update([s, f, s - 4, f - 4, end, f + end - s])
    for f in frames:
        p = source / f"divergence-{f}.jpg"
        if p.is_file():
            value = p.read_bytes()
            h = sha256(value).hexdigest()
            assert h == rows[f]["image_sha256"]
            (dest / "pictures" / (h + ".jpg")).write_bytes(value)


def audit():
    import polars as pl
    from score import IDS, action, accepted, finish

    folder = HERE / "linux"
    g = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    mac = json.loads(gzip.decompress((HERE / "april/run.json.gz").read_bytes()))
    off = g["official"]
    rows = g["rows"]
    assert (g["date"], g["notebook"], g["source"], g["requested"]) == (
        "2026-04-17",
        IDS["candidate"],
        IDS["candidate_agent"],
        420,
    )
    assert (
        off["game_id"] == "blarglike"
        and off["seed"] == mac["practice"]["seed"]
        and off["status"] == "ok"
    )
    assert (
        off["elapsed_s"] == g["requested"]
        or off["elapsed_s"] == g["wall_capped"] < g["requested"]
    )
    assert [r["frame"] for r in rows] == sorted({r["frame"] for r in rows}) and len(
        rows
    ) == off["steps"]
    m = {r["frame"]: r for r in mac["turns"]}
    rmap = {r["frame"]: r for r in rows}
    comparable = [(r, m[r["frame"]]) for r in rows if r["frame"] in m]
    boards = [
        (a, b) for a, b in comparable if a.get("maze_tiles") and b.get("maze_tiles")
    ]
    prefix = 0
    for a, b in zip(rows, mac["turns"]):
        if (a["frame"], action(a), a.get("hud"), a.get("maze_tiles")) != (
            b["frame"],
            action(b),
            b.get("hud"),
            b.get("maze_tiles"),
        ):
            break
        prefix += 1
    [output] = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert output["game_id"] == off["game_id"]
    return dict(
        requested=g["requested"],
        elapsed=off["elapsed_s"],
        wall_capped=g["wall_capped"],
        decisions=len(rows),
        missing=g["grid"]["unobserved_points"],
        errors=off["action_errors"],
        dropped=off["dropped"],
        matching_actions=sum(action(a) == action(b) for a, b in comparable),
        compared_actions=len(comparable),
        matching_boards_and_counters=sum(
            a["hud"] == b["hud"] and a["maze_tiles"] == b["maze_tiles"]
            for a, b in boards
        ),
        compared_boards=len(boards),
        equal_consecutive_decisions=prefix,
        positive_receipts=sum(accepted(b, a) for a, b in zip(rows, rows[1:])),
        raw_score=off["score"],
        output_score=output["score"],
        finishes=[
            finish(e, rmap, g["events"], folder)
            for e in json.loads((folder / "finish.json").read_bytes())
        ],
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["pack"]:
        pack(*(Path(s) for s in sys.argv[2:]))
    else:
        print(json.dumps(audit(), indent=2))
