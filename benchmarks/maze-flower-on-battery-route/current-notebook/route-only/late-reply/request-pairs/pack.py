"""Package the original receipts and selected complete requests after the game."""
import json
from pathlib import Path
import sys
import tarfile


def pack(work):
    capture = json.loads((work / "capture.json").read_bytes())
    episode = json.loads((work / "game/practice.json").read_bytes())
    score = episode.get("practice_score", {})
    paths = ["capture.json","replay.json","builder.json.gz","requests.tar.gz",
        "game/practice.json","game/gga_run_details.json","game/submission.parquet","game/turns.jsonl",
        "game/decision-timings.jsonl","game/notebook/listening.json","game/notebook/agent-timings.jsonl"]
    if episode.get("displayed_peak"):
        paths.extend(["game/best.jpg","game/best.json"])
    if score.get("picture"):
        picture = score["picture"]["image"]
        assert Path(picture).name == picture
        paths.append("game/" + picture)
    with tarfile.open(work / (capture["host"] + ".tar.gz"), "x:gz", compresslevel=5) as archive:
        for name in paths:
            archive.add(work / name, arcname=name, recursive=False)


if __name__ == "__main__":
    pack(Path(sys.argv[1]).resolve())
