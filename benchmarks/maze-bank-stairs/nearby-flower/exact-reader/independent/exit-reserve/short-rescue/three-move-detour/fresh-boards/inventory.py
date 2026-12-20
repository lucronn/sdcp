"""Check prior organizer receipts and resolve undated maze games from their original pictures."""
import argparse
from datetime import date, timedelta
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent


def inspect(runs, reader, draw):
    printed_date = run_path(str(reader))["printed_date"]
    commit = draw["source_commit"]
    words = [commit[:8], commit[8:16]]
    days = [(date(2026, 1, 1) + timedelta(days=int(word, 16) % 365)).isoformat() for word in words]
    assert days == draw["dates"] and words == draw["words"]
    matches = {day: [] for day in days}
    openings = []
    receipts = sorted(runs.rglob("practice.json"))
    if not receipts:
        raise ValueError("The supplied directory has no practice receipts")
    for path in receipts:
        game = json.loads(path.read_bytes())
        day = game.get("practice_date")
        if not day and game.get("game") == "blarglike":
            layout = game.get("opening_layout")
            frames = layout["frames"] if layout else [64, 68]
            rows = {r["frame"]: r for r in map(json.loads, (path.parent / "turns.jsonl").read_bytes().splitlines())
                    if r["frame"] in frames}
            pictures = []
            for frame in frames:
                img = (path.parent / "opening" / f"{frame:05}.jpg").read_bytes()
                digest = sha256(img).hexdigest()
                assert rows[frame]["image_sha256"] == digest
                pictures.append(dict(frame=frame, sha256=digest, pictured_date=printed_date(BytesIO(img))))
            day, = {p["pictured_date"] for p in pictures}
            assert len(pictures) == 2 and (layout is None or day == layout["pictured_date"])
            openings.append(dict(run=str(path.parent.relative_to(runs)), pictures=pictures))
        if day in matches:
            matches[day].append(str(path.relative_to(runs)))
    return dict(draw_commit=commit, receipts=len(receipts), registered_dates=matches, undated_maze=openings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--reader", type=Path)
    parser.add_argument("--draw", type=Path)
    args = parser.parse_args()
    reader = args.reader or HERE.parents[7] / "maze-exits/maze_pixels.py"
    draw = args.draw or HERE.parents[1] / "next-boards.json"
    print(json.dumps(inspect(args.runs, reader, json.loads(draw.read_bytes())), indent=2))
