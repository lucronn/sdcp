"""Keep organizer receipts, actual clicks and original pictures for one practice game."""

import argparse
import gzip
import json
import shutil
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "animated-number-merge"
sys.path[:0] = [str(PREVIOUS), str(PREVIOUS / "early-turns")]
import itertools

from check_archive import inspect
from pack_game import pack


def retain(run, study, archive, identity):
    study.mkdir(parents=True, exist_ok=True)
    for name in ("practice.json", "gga_run_details.json", "submission.parquet"):
        shutil.copyfile(run / name, study / name)
    if not archive.exists():
        pack(run, study, archive, identity)
    checked = inspect(study, archive)
    practice = json.loads((run / "practice.json").read_bytes())
    official = json.loads((run / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ][0]
    rows = list(map(json.loads, (run / "turns.jsonl").read_bytes().splitlines()))
    for name in ("turns.jsonl", "pictures.json"):
        (study / (name + ".gz")).write_bytes(
            gzip.compress((run / name).read_bytes(), mtime=0)
        )
    assert practice["notebook_sha256"] == identity
    assert practice["seed"] == official["seed"] and practice["steps"] == len(rows)
    clicks = []
    for i, r in enumerate(rows):
        if r["tool"] != "click":
            continue
        receipt = rows[i + 1]["previous"] if i + 1 < len(rows) else {}
        clicks.append(
            {
                "frame": r["frame"],
                "seconds": r["seconds"],
                "point": [r["params"]["x"], r["params"]["y"]],
                "image": r["image_sha256"],
                "acknowledged": receipt.get("tool") == "click"
                and receipt.get("ok") is True
                and not any(receipt.get(k) for k in ("error", "dropped", "replaced")),
            }
        )
    bad = [
        r["frame"]
        for a, r in itertools.pairwise(rows)
        if r["previous"].get("ok") is not True
        or r["previous"].get("tool") != a["tool"]
        or any(r["previous"].get(k) for k in ("error", "dropped", "replaced"))
    ]
    cadence = official["cadence_stats"]
    result = {
        "seed": practice["seed"],
        "salt": practice["practice_seed_salt"],
        "seconds": practice["game_s"],
        "notebook": identity,
        "replies": len(rows),
        "missing_frames": sorted(set(range(4, 1200, 4)) - {r["frame"] for r in rows}),
        "controls": dict(Counter(r["tool"] for r in rows)),
        "clicks": clicks,
        "bad_receipts": bad,
        "clean": not (
            bad
            or practice["agent_errors"]
            or official["action_errors"]
            or any(
                cadence.get(k, 0)
                for k in ("refused", "dropped", "replaced", "relaunches", "reloads")
            )
        ),
        "opening": rows[0]["image_sha256"],
        "finish": rows[-1]["image_sha256"],
        "distinct_decision_pictures": len({r["image_sha256"] for r in rows}),
        "raw_score": official["score"],
        "original": checked,
    }
    assert result["finish"] == sha256((study / "finish.jpg").read_bytes()).hexdigest()
    (study / "observations.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "study", "archive"):
        p.add_argument(name, type=Path)
    p.add_argument("identity")
    result = retain(**vars(p.parse_args()))
    print(result["replies"], result["controls"], result["clean"])
