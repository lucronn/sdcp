"""Check the final control and pictured floor crossing after a changed battery proposal."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

from routes import accepted, best_exit
from verify import read_picture


def measure(folder):
    exported = (folder / "run.json.gz").exists()
    if exported:
        with gzip.open(folder / "run.json.gz") as stream:
            turns = json.load(stream)["turns"]
        events = json.loads((folder / "batteries.json").read_bytes())
    else:
        turns = [
            json.loads(line)
            for line in (folder / "turns.jsonl").read_bytes().splitlines()
        ]
        source = folder / "batteries.jsonl"
        events = (
            list(map(json.loads, source.read_bytes().splitlines()))
            if source.exists()
            else []
        )
    rows = {r["frame"]: r for r in turns}

    def pictured(row):
        digest = row["image_sha256"]
        photo = (
            (folder / "pictures" / (digest + ".jpg"))
            if exported
            else (folder / f"battery-{row['frame']}.jpg")
        )
        assert sha256(photo.read_bytes()).hexdigest() == digest
        board, hud = read_picture(photo)
        assert board == row["maze_tiles"] and hud == row["hud"]
        return board, hud

    result = []
    for event in events:
        frame = event["frame"]
        first = rows[frame]
        board, hud = pictured(first)
        assert (hud["floor"], hud["battery"], board.index("@"), board.index(">")) == (
            event["floor"],
            event["charge"],
            event["player"],
            event["stairs"],
        )
        assert (first["tool"], first["params"]) == (event["tool"], event["issued"])
        ordinary, proposed = event["ordinary"], event["proposed"]
        summary = dict(
            frame=frame,
            starting_hud=hud,
            starting_board_sha256=sha256(board.encode()).hexdigest(),
            starting_jpeg=first["image_sha256"],
            ordinary=ordinary,
            proposed=proposed,
            issued=first["params"],
            ordinary_exit=best_exit(board, hud["battery"], ordinary),
            proposed_exit=best_exit(board, hud["battery"], proposed),
        )
        result.append(summary)
        if event["issued"] != {"key": proposed}:
            summary["outcome"] = "final routing selected another arrow"
            continue
        previous = first
        arrows = []
        for stamp in range(frame + 4, frame + 49, 4):
            current = rows.get(stamp)
            if not current or not accepted(current, previous):
                summary["outcome"] = "missing receipt before next floor"
                break
            if previous["tool"] == "press_key":
                arrows.append(previous["params"]["key"])
            arrival_hud = current.get("hud") or {}
            if arrival_hud.get("floor") == hud["floor"] + 1 and current.get(
                "maze_tiles"
            ):
                _, observed = pictured(current)
                summary.update(
                    outcome="pictured next floor",
                    arrival_frame=stamp,
                    elapsed_game_s=(stamp - frame) / 20,
                    arrows=arrows,
                    arrival_hud=observed,
                    arrival_jpeg=current["image_sha256"],
                )
                break
            if arrival_hud.get("battery") == 0:
                summary["outcome"] = "depleted before crossing"
                break
            previous = current
        else:
            summary["outcome"] = "no next floor in 48 frames"
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path(sys.argv[1]).resolve()), indent=2))
