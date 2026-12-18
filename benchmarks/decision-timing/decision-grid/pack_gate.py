"""Retain each ordinary Linux qualification receipt and the paired evidence for every turn."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import polars as pl


def read(path):
    return json.loads(path.read_bytes())


def pack(root, destination):
    r = read(root / "practice.json")
    sessions = r.get("episodes", [r])
    details = read(root / "gga_run_details.json")["per_game_results"]
    parquet = pl.read_parquet(root / "submission.parquet").to_dicts()
    games = {}
    notebook = read(root / "notebook/listening.json")["notebook_sha256"]
    src = sha256((root / "notebook/agent.py").read_bytes()).hexdigest()
    for ep in sessions:
        game = ep["game"]
        d = root / ep["evidence_directory"]
        assert read(d / "practice.json") == ep and ep["gateway_row"] in parquet
        official = next(x for x in details if x["game_id"] == game)
        assert official["steps"] == ep["steps"] and official["status"] == "ok"
        assert (ep["notebook_sha256"], ep["source_sha256"]) == (notebook, src)
        assert ep.get("practice_request_builder", "stock") == "stock"
        turns = []
        journal, clock = d / "turns.jsonl", d / "decision-timings.jsonl"
        for a, b in zip(
            journal.read_bytes().splitlines(),
            clock.read_bytes().splitlines(),
            strict=True,
        ):
            t, c = json.loads(a), json.loads(b)
            assert (
                t["frame"] == c["frame"]
                and t["seconds"] == c["seconds"]
                and t["relay_ms"] == c["relay_ms"]
            )
            if t["seconds"] <= 12:
                assert (
                    sha256(
                        (d / "opening" / f"{t['frame']:05d}.jpg").read_bytes()
                    ).hexdigest()
                    == t["image_sha256"]
                )
            row = {
                k: t[k]
                for k in (
                    "frame",
                    "fps",
                    "grid_frames",
                    "seconds",
                    "tool",
                    "params",
                    "previous",
                    "image_sha256",
                    "relay_ms",
                )
            }
            row.update(
                agent_wall_ns=c["agent_wall_ns"],
                agent_cpu_ns=c["agent_thread_cpu_ns"],
                participant_ok=c["ok"],
            )
            turns.append(row)
        assert len(turns) == ep["steps"]
        fields = (
            "game",
            "practice_date",
            "game_s",
            "steps",
            "wall_capped_s",
            "agent_errors",
            "refused",
            "dropped",
            "gateway_row",
            "decision_grid",
        )
        games[game] = dict(
            receipt={k: ep[k] for k in fields},
            turns=turns,
            sources={
                p.name: sha256(p.read_bytes()).hexdigest()
                for p in (journal, clock, d / "practice.json")
            },
        )
    assert len(parquet) == len(games) == len(details)
    result = dict(
        notebook=notebook,
        source=src,
        games=games,
        parquet=parquet,
        sources={
            f: sha256((root / f).read_bytes()).hexdigest()
            for f in ("practice.json", "submission.parquet", "gga_run_details.json")
        },
    )
    destination.write_bytes(
        gzip.compress(json.dumps(result, separators=(",", ":")).encode(), mtime=0)
    )
    print(root.name, {g: len(v["turns"]) for g, v in games.items()})


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
