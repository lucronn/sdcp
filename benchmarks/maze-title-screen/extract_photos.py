"""Copy the first game picture and the first board on which the participant moves."""

import json
import sys
from hashlib import sha256
from pathlib import Path


def select(out, runs):
    images = out / "pictures"
    images.mkdir(exist_ok=True, parents=True)
    manifest = []
    for run in runs:
        turns = list(map(json.loads, (run / "turns.jsonl").read_text().splitlines()))
        start = turns[0]
        move = next(
            x
            for x in turns
            if x["tool"] == "press_key"
            and x["params"].get("key", "").startswith("Arrow")
        )
        for label, turn in [("title", start), ("play", move)]:
            frame = turn["frame"]
            body = (run / "opening" / f"{frame:05d}.jpg").read_bytes()
            digest = sha256(body).hexdigest()
            assert digest == turn["image_sha256"]
            path = images / (digest + ".jpg")
            if path.exists():
                assert path.read_bytes() == body
            else:
                path.write_bytes(body)
            manifest.append(
                {
                    "run": run.name,
                    "label": label,
                    "frame": frame,
                    "action": [turn["tool"], turn["params"]],
                    "sha256": digest,
                }
            )
    (out / "photos.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    select(Path(sys.argv[1]), list(map(Path, sys.argv[2:])))
