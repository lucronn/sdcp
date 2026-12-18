"""Preserve a bounded Linux practice and compare its witnessed route with the Mac game."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent


def pack(run, out):
    run, out = Path(run), Path(out)
    pictures = out / "pictures"
    pictures.mkdir(parents=True)
    p = json.loads((run / "practice.json").read_bytes())
    [official] = json.loads((run / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ]
    ready = json.loads((run / "notebook/listening.json").read_bytes())
    assert (
        p["notebook_sha256"] == ready["notebook_sha256"]
        and p["source_sha256"]
        == sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
    )
    rows = []
    for line in (run / "turns.jsonl").read_bytes().splitlines():
        t = json.loads(line)
        rows.append(
            {
                k: t.get(k)
                for k in (
                    "frame",
                    "tool",
                    "params",
                    "image_sha256",
                    "previous",
                    "hud",
                    "maze_tiles",
                )
            }
        )
    index = {r["frame"]: r for r in rows}
    for frame in (816, 864, 3016, 3064):
        photo = run / f"divergence-{frame}.jpg"
        if photo.is_file():
            data = photo.read_bytes()
            h = sha256(data).hexdigest()
            assert index[frame]["image_sha256"] == h
            (pictures / (h + ".jpg")).write_bytes(data)
    log = run / "harvest.jsonl"
    events = (
        [json.loads(l) for l in log.read_bytes().splitlines()] if log.exists() else []
    )
    info = dict(
        notebook=ready["notebook_sha256"],
        source=p["source_sha256"],
        date=p["practice_date"],
        requested=round(p["minutes"] * 60),
        wall_capped=p.get("wall_capped_s"),
        grid=p["decision_grid"],
        official=official,
        events=events,
        rows=rows,
    )
    (out / "run.json.gz").write_bytes(
        gzip.compress(json.dumps(info, separators=(",", ":")).encode(), mtime=0)
    )
    (out / "submission.parquet").write_bytes((run / "submission.parquet").read_bytes())


def verify():
    from results import accepted, action, replay
    import polars as pl

    folder = HERE / "linux"
    data = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    mac = json.loads(gzip.decompress((HERE / "april/run.json.gz").read_bytes()))
    ids = json.loads((HERE / "identity.json").read_bytes())
    g = data["official"]
    assert (data["notebook"], data["source"]) == (
        ids["candidate"],
        ids["candidate_agent"],
    )
    assert data["date"] == mac["practice"]["practice_date"] == "2026-04-17"
    assert (
        data["requested"] == 240
        and g["seed"] == mac["practice"]["seed"]
        and g["status"] == "ok"
        and g["game_id"] == "blarglike"
    )
    assert g["elapsed_s"] <= data["requested"] and (
        g["elapsed_s"] == data["requested"] or g["elapsed_s"] == data["wall_capped"]
    )
    rows = data["rows"]
    lookup = {r["frame"]: r for r in rows}
    assert len(rows) == g["steps"] == len(lookup)
    mr = {r["frame"]: r for r in mac["turns"]}
    pairs = [(r, mr[r["frame"]]) for r in rows if r["frame"] in mr]
    boards = [(a, b) for a, b in pairs if a.get("maze_tiles") and b.get("maze_tiles")]
    follow = {r["frame"]: r for r in data["events"] if r["kind"] == "follow"}
    for f, r in follow.items():
        assert action(r) == action(lookup[f])
    routes = [
        replay(r, follow, lookup, folder)
        for r in data["events"]
        if r["kind"] == "begin"
    ]
    [output] = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert output["game_id"] == g["game_id"]
    return dict(
        requested=data["requested"],
        elapsed=g["elapsed_s"],
        wall_capped=data["wall_capped"],
        steps=len(rows),
        missing_within_play=data["grid"]["unobserved_points"],
        errors=g["action_errors"],
        dropped=g["dropped"],
        matching_actions=sum(action(a) == action(b) for a, b in pairs),
        compared_actions=len(pairs),
        matching_boards_and_counters=sum(
            a["maze_tiles"] == b["maze_tiles"] and a["hud"] == b["hud"]
            for a, b in boards
        ),
        comparable_boards=len(boards),
        unchanged_jpeg_bytes=sum(
            a["image_sha256"] == b["image_sha256"] for a, b in pairs
        ),
        positive_receipts=sum(accepted(b, a) for a, b in zip(rows, rows[1:])),
        routes=routes,
        raw_score=g["score"],
        output_score=output["score"],
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["pack"]:
        pack(*sys.argv[2:])
    else:
        print(json.dumps(verify(), indent=2))
