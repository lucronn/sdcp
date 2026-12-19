"""Keep a portable copy of the original receipt, decision ledger and requested pictures."""

import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import shutil


def export(raw, target, include_crossings=True):
    target.mkdir(parents=True, exist_ok=True)
    pictures = target / "pictures"
    pictures.mkdir(exist_ok=True)

    def read(name):
        return json.loads((raw / name).read_bytes())

    receipt = read("practice.json")
    fields = (
        "game",
        "practice_date",
        "seed",
        "game_s",
        "steps",
        "decision_grid",
        "raw_score",
        "gateway_row",
        "notebook_sha256",
        "source_sha256",
        "agent_errors",
        "refused",
        "dropped",
        "wall_capped_s",
        "rendering",
        "displayed_peak",
        "practice_score",
    )
    rows = [
        json.loads(line) for line in (raw / "turns.jsonl").read_bytes().splitlines()
    ]
    digests = {r["image_sha256"] for r in rows}
    doc = dict(
        practice={key: receipt[key] for key in fields if key in receipt},
        served=read("notebook/listening.json")["notebook_sha256"],
        official=read("gga_run_details.json")["per_game_results"],
        attempts=receipt.get("maze_attempts", []),
        turns=rows,
    )
    (target / "run.json.gz").write_bytes(
        gzip.compress(json.dumps(doc, separators=(",", ":")).encode(), mtime=0)
    )
    shutil.copyfile(raw / "submission.parquet", target / "submission.parquet")
    for attempt in doc["attempts"]:
        for role in ("opening", "peak", "depletion"):
            item = attempt.get(role)
            if item:
                data = (raw / item["image"]).read_bytes()
                assert (
                    sha256(data).hexdigest() == item["sha256"]
                    and item["sha256"] in digests
                )
                (pictures / (item["sha256"] + ".jpg")).write_bytes(data)
    for path in (raw / "crossing").glob("*.jpg") if include_crossings else ():
        data = path.read_bytes()
        assert path.stem == sha256(data).hexdigest() and path.stem in digests
        (pictures / path.name).write_bytes(data)
    print(target.name, len(rows), len(list(pictures.glob("*.jpg"))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--attempts-only", action="store_true", help="Keep the opening, peak and depletion pictures.")
    args = parser.parse_args()
    export(args.raw, args.target, include_crossings=not args.attempts_only)
