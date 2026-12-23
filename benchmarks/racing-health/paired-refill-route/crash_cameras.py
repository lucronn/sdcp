"""Read the last photographed car before each crash on a chosen road."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median

from pair_results import parsed, read, timeline


def car_gap(box, x, y):
    left, top, right, bottom = box
    return max(left - (x + 8), (x - 8) - right, 0), max(
        top - (y + 8), (y - 8) - bottom, 0
    )


def inspect(race, crashes, candidate, kit):
    sys.path[:0] = [str(candidate), str(kit)]
    import agent
    from race_score import read_race_score

    frames = timeline(parsed(race, "packets.jsonl"))
    results = []
    for crash in crashes:
        readings = {}
        last = None
        for tick in range(max(1, crash - 61), crash + 1):
            key = frames[tick]
            jpg = (race / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(jpg).hexdigest() == key
            image = agent.track_image(jpg)
            scene, score = read_race_score(image)
            if scene != "racing":
                continue
            colors = agent.race_colors(image)
            car = agent.track_player(colors.car, colors.filled)
            if car is None:
                continue
            x, y, _ = car
            fill = int(
                median(
                    sum(
                        colors.filled.getpixel((col, row)) > 0
                        for row in range(max(0, y - 8), min(256, y + 8))
                    )
                    for col in range(max(0, x - 2), min(256, x + 3))
                )
            )
            readings[tick] = (key, fill)
            if tick < crash - 8:
                continue
            obstacles = [
                box
                for box in agent.component_boxes(colors.hazards)
                if box[2] - box[0] >= 4 and box[3] - box[1] >= 4
            ]

            nearest, gap = min(
                ((b, car_gap(b, x, y)) for b in obstacles),
                key=lambda pair: sum(i * i for i in pair[1]),
                default=(None, None),
            )
            last = {
                "crash_frame": crash,
                "camera_frame": tick,
                "sha256": key,
                "pictured_score": score,
                "car": [x, y],
                "colored_rows_of_16": fill,
                "nearest_orange_box": list(nearest) if nearest else None,
                "edge_gap_xy": list(gap) if gap else None,
            }
        if last is None:
            raise ValueError(f"No racing camera with a car before crash {crash}")
        first = last["camera_frame"] + 1
        while first - 1 in readings and readings[first - 1][1] <= 1:
            first -= 1
        earlier = readings.get(crash - 20)
        last["one_second_before"] = (
            {"sha256": earlier[0], "colored_rows_of_16": earlier[1]}
            if earlier
            else None
        )
        last["consecutive_near_empty_pictures"] = last["camera_frame"] - first + 1
        last["first_near_empty_picture"] = first if first in readings else None
        results.append(last)
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("folder", "candidate", "kit", "output"):
        cli.add_argument(n, type=Path)
    cli.add_argument("--check", action="store_true")
    a = cli.parse_args()
    rows = {}
    for role in ("release", "trial"):
        audit = read(a.folder / (role + "-audit.json"))
        assert audit["complete"]
        race = a.folder / (audit["road"] + "-" + role)
        seed = read(race / "practice.json")["practice_racing_layout"]["seed"]
        assert rows.setdefault("seed", seed) == seed
        assert rows.setdefault("road", audit["road"]) == audit["road"]
        rows[role] = inspect(
            race,
            audit["crash_frames"],
            a.candidate,
            a.kit,
        )
    if a.check:
        assert rows == read(a.output)
    else:
        a.output.write_text(json.dumps(rows, indent=2) + "\n")
    for row in rows["trial"]:
        print(
            row["crash_frame"],
            row["camera_frame"],
            row["car"],
            row["colored_rows_of_16"],
            row["edge_gap_xy"],
        )
