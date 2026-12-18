"""Save a bounded Linux run and compare its received pictures and controls with the Mac."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "maze-harvest-memory"


def pack(source, destination):
    sys.path.insert(0, str(PARENT))
    from prefix import pack as save

    save(source, destination)
    index = json.loads(gzip.decompress((destination / "run.json.gz").read_bytes()))
    rows = {r["frame"]: r for r in index["rows"]}
    starts = [e for e in index["events"] if e["kind"] == "begin"]
    ordered = sorted(starts, key=lambda e: -len(e["plan"]))
    selected = {e["frame"]: e for e in starts[:2] + ordered[:2]}
    for f, e in selected.items():
        tape = e["plan"]
        for frame in (
            f,
            tape[0]["frame"],
            tape[-1]["frame"],
            f + tape[-1]["frame"] - tape[0]["frame"],
        ):
            picture = source / f"divergence-{frame}.jpg"
            if not picture.is_file():
                continue
            data = picture.read_bytes()
            h = sha256(data).hexdigest()
            assert rows[frame]["image_sha256"] == h
            (destination / "pictures" / (h + ".jpg")).write_bytes(data)


def audit():
    import polars as pl
    from measure import IDS, action, accepted, route_reports

    folder = HERE / "linux"
    data = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    mac = json.loads(gzip.decompress((HERE / "april/run.json.gz").read_bytes()))
    g = data["official"]
    assert (data["date"], data["notebook"], data["source"], data["requested"]) == (
        "2026-04-17",
        IDS["candidate"],
        IDS["candidate_agent"],
        480,
    )
    assert (
        g["game_id"] == "blarglike"
        and g["seed"] == mac["practice"]["seed"]
        and g["status"] == "ok"
    )
    assert (
        g["elapsed_s"] == data["requested"]
        or g["elapsed_s"] == data["wall_capped"] < data["requested"]
    )
    m = {r["frame"]: r for r in mac["turns"]}
    rows = data["rows"]
    assert [r["frame"] for r in rows] == sorted(set(r["frame"] for r in rows)) and len(
        rows
    ) == g["steps"]
    pairs = [(a, m[a["frame"]]) for a in rows if a["frame"] in m]
    common_prefix = 0
    for a, b in zip(rows, mac["turns"]):
        if (a["frame"], action(a), a.get("maze_tiles"), a.get("hud")) != (
            b["frame"],
            action(b),
            b.get("maze_tiles"),
            b.get("hud"),
        ):
            break
        common_prefix += 1
    boards = [(a, b) for a, b in pairs if a.get("maze_tiles") and b.get("maze_tiles")]
    assert pairs and boards
    [row] = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert row["game_id"] == g["game_id"]
    return dict(
        requested=data["requested"],
        elapsed=g["elapsed_s"],
        wall_capped=data["wall_capped"],
        decisions=len(rows),
        missing=data["grid"]["unobserved_points"],
        errors=g["action_errors"],
        dropped=g["dropped"],
        matching_actions=sum(action(a) == action(b) for a, b in pairs),
        compared_actions=len(pairs),
        consecutive_equal_controls_boards_and_counters=common_prefix,
        matching_boards_and_counters=sum(
            a["maze_tiles"] == b["maze_tiles"] and a["hud"] == b["hud"]
            for a, b in boards
        ),
        compared_boards=len(boards),
        identical_jpegs=sum(a["image_sha256"] == b["image_sha256"] for a, b in pairs),
        acknowledged=sum(accepted(a, b) for b, a in zip(rows, rows[1:])),
        raw_score=g["score"],
        output_score=row["score"],
        routes=route_reports(data["events"], rows, folder),
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["pack"]:
        pack(*(Path(s) for s in sys.argv[2:]))
    else:
        print(json.dumps(audit(), indent=2))
