"""Retain the organizer receipt and replayable current-picture navigator inputs."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

run, reports, asset = map(Path,sys.argv[1:])
ids=json.loads((reports/"identity.json").read_bytes())
def lines(file):
    return [json.loads(s) for s in file.read_text().splitlines()]
nav=lines(run/"capture/navigator.jsonl")
turns=lines(run/"turns.jsonl")
practice=json.loads((run/"practice.json").read_bytes())
official=json.loads((run/"gga_run_details.json").read_bytes())["per_game_results"]
assert practice["notebook_sha256"]==ids["parent"] and practice["source_sha256"]==ids["parent_agent"]
assert len(nav)==len(turns)==practice["steps"]==official[0]["steps"]
photos={}
for obs,row in zip(nav,turns,strict=True):
    assert obs["frame"]==row["frame"] and obs["elapsed_s"]==row["seconds"]
    assert obs["image"]==row["image_sha256"] and (obs["returned"]["tool"],obs["returned"]["params"])==(row["tool"],row["params"])
    assert obs["last_action"] == (row["previous"] or {})
    key=obs["image"]
    if key not in photos:
        photo=run/"capture/pictures"/(key+".jpg")
        data=photo.read_bytes()
        assert sha256(data).hexdigest()==key and len(data)==row["image_bytes"]
        photos[key]=photo
assert set(photos)=={p.stem for p in (run/"capture/pictures").glob("*.jpg")}
with tarfile.open(asset,"x:xz",preset=2) as tape:
    tape.add(run/"capture/navigator.jsonl","navigator.jsonl")
    for key,p in sorted(photos.items()):
        tape.add(p,"pictures/"+key+".jpg")
report=dict(navigator=nav,turns=turns,practice=practice,official=official)
(reports/"capture.json.gz").write_bytes(gzip.compress(json.dumps(report,separators=(",",":")).encode(),mtime=0))
(reports/"submission.parquet").write_bytes((run/"submission.parquet").read_bytes())
print(json.dumps(dict(sha256=sha256(asset.read_bytes()).hexdigest(),bytes=asset.stat().st_size,pictures=len(photos),
                      decisions=len(nav),rescue_calls=sum(len(r["rescue"]) for r in nav),
                      name=asset.name),indent=2))
