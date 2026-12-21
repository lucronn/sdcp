"""Compare exact and one-pixel pickup confirmations on a captured organizer flight."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import dist
from pathlib import Path
import sys


def close(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 1


def shifts(previous, current):
    matches = {}
    for pos in current - previous:
        options = [prior for prior in previous if close(pos, prior)]
        if len(options) != 1 or options[0] in current:
            continue
        prior = options[0]
        if sum(close(point, prior) for point in current) == 1:
            matches[pos] = prior
    return matches


def nearest(options, ship):
    if not options or ship is None:
        return None
    nearest_point = min(sorted(options), key=lambda p: dist(ship, p))
    return nearest_point if dist(ship, nearest_point) <= 74 else None


def inspect(folder, reader, pictures=None):
    if pictures is None:
        pictures = folder / "decision-pictures"
    rows = [json.loads(line) for line in (folder / "turns.jsonl").read_text().splitlines()]
    counts = Counter(turns=len(rows))
    images = []
    previous = set()
    previous_row = None
    ship = None
    missing = 0
    for row in rows:
        jpeg = (pictures / (row["image_sha256"] + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == row["image_sha256"]
        board, _ = reader.game_frame(jpeg)
        rgb = board.split()
        white = reader.white_pixels(*rgb)
        menu = reader.play_button(white) is not None
        current = set() if menu else reader.flight_shields(*rgb, white)
        consecutive = previous_row and row["frame"] == previous_row["frame"] + 4
        receipt = row.get("previous") or {}
        eligible = bool(consecutive and not menu and not previous_row["menu"] and
                        receipt.get("ok") is True and not receipt.get("dropped") and
                        not receipt.get("error") and receipt.get("frame") == row["frame"])
        if menu:
            missing, ship = 0, None
        else:
            visible = reader.player_ship(*rgb, white)
            if visible is None:
                missing += 1
                if missing > 2:
                    ship = None
            else:
                ship, missing = visible, 0
        exact = previous & current if eligible else set()
        new = shifts(previous, current) if eligible else {}
        old_goal = nearest(exact, ship)
        new_goal = nearest(exact | new.keys(), ship)
        counts.update(eligible=int(eligible), pictured=bool(current), exact=bool(exact),
                      shifted=bool(new), installed_destination=old_goal is not None,
                      changed_destination=old_goal != new_goal)
        images.append(dict(frame=row["frame"], seconds=row["seconds"], image=row["image_sha256"],
                           menu=menu, ship=ship, centers=sorted(current), eligible=eligible,
                           exact=sorted(exact), shifted=sorted(new.items()),
                           installed=old_goal, trial=new_goal))
        previous = current
        previous_row = images[-1]
    return dict(counts=dict(counts), rows=images)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reader", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.reader.resolve()))
    import agent
    checked = inspect(args.capture, agent)
    args.output.write_text(json.dumps(checked, separators=(",", ":")) + "\n")
    print(json.dumps(checked["counts"]))
