"""Archive the four ordinary organizer receipts and the original result pictures."""

import argparse
from hashlib import sha256
import gzip
import json
import shutil
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("raw", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument(
    "role", nargs="?", choices=("candidate", "selected"), default="candidate"
)
parser.add_argument(
    "--identities", type=Path, default=Path(__file__).with_name("identity.json")
)
args = parser.parse_args()
raw, out, role = args.raw, args.out, args.role
out.mkdir(exist_ok=True)
photos = out / "pictures"
photos.mkdir(exist_ok=True)


def read(path):
    return json.loads(path.read_bytes())


run = read(raw / "practice.json")
official = read(raw / "gga_run_details.json")
listener = read(raw / "notebook/listening.json")
identities = read(args.identities)
expected = identities[role]
assert run["source_sha256"] == identities[role + "_agent"]
assert run["notebook_sha256"] == listener["notebook_sha256"] == expected
assert (
    run["source_sha256"] == sha256((raw / "notebook/agent.py").read_bytes()).hexdigest()
)
assert run["practice_date"] == "2026-07-23"
games = {}
for ep in run["episodes"]:
    name = ep["game"]
    folder = raw / ep["evidence_directory"]
    assert read(folder / "practice.json") == ep
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    assert len(rows) == ep["steps"]
    evidence = []
    for p in sorted(folder.glob("*.jpg")):
        b = p.read_bytes()
        h = sha256(b).hexdigest()
        if any(r["image_sha256"] == h for r in rows):
            dest = photos / (h + ".jpg")
            if not dest.exists():
                dest.write_bytes(b)
            evidence.append([p.name, h])
    games[name] = dict(receipt=ep, turns=rows, pictures=evidence)
assert set(games) == {"off_line", "blarglike", "cavebots", "asteroid_capitalist"}
data = dict(
    notebook=expected,
    agent=run["source_sha256"],
    date=run["practice_date"],
    games=games,
    official=official["per_game_results"],
    order=run["game_order"],
)
shutil.copyfile(raw / "submission.parquet", out / "submission.parquet")
(out / "circuit.json.gz").write_bytes(
    gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0)
)
print(
    [
        (g, e["receipt"]["steps"], e["receipt"].get("practice_score", {}).get("value"))
        for g, e in games.items()
    ]
)
