"""Archive the four ordinary organizer receipts and the original result pictures."""

from hashlib import sha256
import gzip
import json
import shutil
import sys
from pathlib import Path

raw, out = map(Path, sys.argv[1:3])
role = sys.argv[3] if len(sys.argv) > 3 else "candidate"
assert role in ("selected", "candidate")
out.mkdir(exist_ok=True)
photos = out / "pictures"
photos.mkdir(exist_ok=True)


def read(path):
    return json.loads(path.read_bytes())


run = read(raw / "practice.json")
official = read(raw / "gga_run_details.json")
listener = read(raw / "notebook/listening.json")
identities = read(Path(__file__).with_name("identity.json"))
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
