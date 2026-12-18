"""Keep the ordinary practice receipt, original turn journal and six event exhibits."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path


def collect(run, dest, contest):
    dest.mkdir(parents=True, exist_ok=True)
    receipt = json.loads((run / "practice.json").read_text())
    folder = run / receipt["evidence_directory"]
    journal = (folder / "turns.jsonl").read_bytes()
    rows = [json.loads(line) for line in journal.splitlines()]
    assert len(rows) == receipt["steps"]
    selected = contest / "runs/verified-notebooks/current.ipynb"
    hashes = {name: sha256((contest / name).read_bytes()).hexdigest() for name in
              ("cave_practice.py", "cave_excavation.py", "cave_practice_digits.py")}
    assert sha256(selected.read_bytes()).hexdigest() == receipt["notebook_sha256"]
    keys = ("game", "steps", "game_s", "seed", "notebook_sha256", "source_sha256", "agent_errors",
            "refused", "dropped", "wall_capped_s", "cave_digs", "cave_builds", "cave_survival")
    payload = dict(practice={key: receipt[key] for key in keys}, observer_sha256=hashes,
                   journal_sha256=sha256(journal).hexdigest())
    digs = [r["dig_outcome"]["click_frame"] for r in rows if r.get("dig_outcome", {}).get("outcome") == "excavated"]
    purchases = [r["cave_build_spend"]["frame"] for r in rows if "cave_build_spend" in r]
    dig_exhibits = {3816, 4428, 7548, 8256, 10356, *digs[-1:]}
    purchase_exhibits = {3952, *purchases[-1:]}
    files = {}
    for row in rows:
        event = row.get("dig_outcome", {})
        exhibit = None
        if event.get("outcome") == "excavated" and event["click_frame"] in dig_exhibits:
            exhibit = event["image"]
        for key in ("cave_build_offer", "cave_build_spend"):
            event = row.get(key, {})
            if event.get("frame") in purchase_exhibits:
                exhibit = event["image"]
        if exhibit:
            data = (folder / exhibit).read_bytes()
            files[exhibit] = sha256(data).hexdigest()
            if exhibit.endswith(".jpg"):
                assert files[exhibit] == row["image_sha256"]
            (dest / exhibit).write_bytes(data)
    payload["exhibits"] = files
    (dest / "practice.json").write_text(json.dumps(payload, indent=2) + "\n")
    (dest / "turns.jsonl.gz").write_bytes(gzip.compress(journal, mtime=0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("contest", type=Path)
    args = parser.parse_args()
    collect(args.run, args.dest, args.contest)
