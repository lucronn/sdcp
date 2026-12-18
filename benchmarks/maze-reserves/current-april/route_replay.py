"""Match the shorter run to the full game and check the route against five original JPEGs."""

import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path

import polars as pl
from capture import FRAMES
from PIL import Image
from verify import HERE, available, board, counters, first_moves, minimum, read_picture


def pack(run):
    facts = json.loads((run / "practice.json").read_bytes())
    ready = json.loads((run / "notebook/listening.json").read_bytes())
    assert (
        facts["source_sha256"]
        == sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
    )
    out = HERE / "route"
    out.mkdir(exist_ok=True)
    prefix = []
    for line in (run / "turns.jsonl").read_bytes().splitlines():
        row = json.loads(line)
        prefix.append([row["frame"], row["image_sha256"], row["tool"], row["params"]])
        if row["frame"] in FRAMES:
            raw = (run / (f"route-{row['frame']}.jpg")).read_bytes()
            h = sha256(raw).hexdigest()
            assert h == row["image_sha256"]
            (out / (h + ".jpg")).write_bytes(raw)
    record = {
        "played": ready["notebook_sha256"],
        "source": facts["source_sha256"],
        "seconds": facts["game_s"],
        "date": facts["practice_date"],
        "seed": facts["seed"],
        "row": facts["gateway_row"],
        "missing": facts["decision_grid"]["unobserved_points"],
        "errors": sum(facts[k] for k in ("agent_errors", "refused", "dropped")),
        "prefix": prefix,
        "policy": [
            json.loads(l)
            for l in (run / "route-policy.jsonl").read_bytes().splitlines()
        ],
    }
    (out / "prefix.json.gz").write_bytes(
        gzip.compress(json.dumps(record, separators=(",", ":")).encode(), mtime=0)
    )
    (out / "submission.parquet").write_bytes((run / "submission.parquet").read_bytes())


def verify():
    data = json.loads(gzip.decompress((HERE / "run.json.gz").read_bytes()))
    short = json.loads(gzip.decompress((HERE / "route/prefix.json.gz").read_bytes()))
    a = data["practice"]
    assert (
        short["played"] == a["notebook_sha256"]
        and short["source"] == a["source_sha256"]
    )
    assert (
        short["seed"] == a["seed"]
        and short["date"] == a["practice_date"]
        and short["seconds"] == 200
    )
    assert pl.read_parquet(HERE / "route/submission.parquet").to_dicts() == [
        short["row"]
    ]
    assert short["missing"] == short["errors"] == 0 and len(short["prefix"]) == 999
    prefix = data["turns"][: len(short["prefix"])]
    for row, match in zip(prefix, short["prefix"], strict=True):
        assert [row["frame"], row["image_sha256"], row["tool"], row["params"]] == match
    rows = {t["frame"]: t for t in prefix}
    for step in short["policy"]:
        assert (step["tool"], step["params"]) == (
            rows[step["frame"]]["tool"],
            rows[step["frame"]]["params"],
        )
    reading = {}
    for f in sorted(FRAMES):
        t = rows[f]
        h = t["image_sha256"]
        path = HERE / "route" / (h + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == h
        with Image.open(path) as img:
            assert counters(img.convert("RGB")) == t["hud"]
        if f == 3984:
            assert t["hud"]["battery"] == 0
            continue
        layout, hud = read_picture(path)
        assert board(t) is not None
        assert layout.replace("f", ".") == board(t).replace("f", ".")
        reading[f] = (layout, hud)
    before, h = reading[3708]
    after, h2 = reading[3716]
    next_floor, h3 = reading[3824]
    calculations = {
        "possible_exit_charge": first_moves(before, h["battery"]),
        "best_after": available(after, h2["battery"]),
        "following_floor_needs": minimum(next_floor),
        "following_floor_entry": h3["battery"],
    }
    decision = next(item for item in short["policy"] if item["frame"] == 3708)
    return {
        "matched_prefix": len(prefix),
        "original_jpegs": len(FRAMES),
        "verified_decision": decision,
        "route": calculations,
        "replay_dropped": short["errors"],
        "missed": short["missing"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    args = parser.parse_args()
    if args.collect:
        pack(args.collect)
    print(json.dumps(verify(), indent=2))
