"""Check the wall-capped July attempt, including its original peak and missing turns."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent


def measure(base, study):
    sys.path.insert(0, str(study.parent / "maze-reserves/current-april"))
    from verify import accepted, counters
    doc = json.loads(gzip.decompress((base/"run.json.gz").read_bytes()))
    facts, rows = doc["practice"], doc["turns"]
    [official] = doc["official"]
    ids = json.loads((study/"identity.json").read_bytes())
    assert ids["candidate"] == doc["served"] == facts["notebook_sha256"]
    assert ids["candidate_agent"] == facts["source_sha256"]
    assert official["game_id"] == facts["game"] == "blarglike" and facts["practice_date"] == "2026-07-23"
    assert official["seed"] == facts["seed"] and facts["game_s"] == official["elapsed_s"] == official["wall_capped_s"] < 600
    assert official["steps"] == len(rows) == len({r["frame"] for r in rows}) == facts["steps"]
    assert [facts["gateway_row"]] == pl.read_parquet(base/"submission.parquet").to_dicts()
    assert all(accepted(b,a) for a,b in zip(rows,rows[1:]))
    missing = sorted(set(range(4,rows[-1]["frame"] + 1,4)) - {r["frame"] for r in rows})
    assert len(missing) == facts["decision_grid"]["unobserved_points"]
    peak = facts["displayed_peak"]
    witness = next(r for r in rows if r["frame"] == peak["frame"])
    assert sha256((base/"peak.jpg").read_bytes()).hexdigest() == witness["image_sha256"]
    with Image.open(base/"peak.jpg") as im:
        hud = counters(im.convert("RGB"))
    assert hud == witness["hud"] and hud == {k:peak[k] for k in hud}
    assert hud["score"] == max(r["hud"]["score"] for r in rows if r.get("hud"))
    return dict(game_seconds=facts["game_s"], wall_limit_seconds=official["render_stats"]["wall_s"], delivered=len(rows),
                missing_before_cap=missing, highest_displayed=hud, qualifying_600_seconds=False)


if __name__ == "__main__":
    print(json.dumps(measure(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
