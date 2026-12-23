"""Check which participant cameras could show the actual return after a double pickup."""

from argparse import ArgumentParser
from hashlib import sha256
from math import ceil, floor
from pathlib import Path
import json
import sys


def run(root, study, entrant, kit):
    sys.path[:0] = list(map(str, (study, entrant, kit)))
    import agent
    from experiment import choices, read, ROAD
    from probe_results import parsed, timeline

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(study / "builds.json")["control"]["agent"]
    )
    result = read(study / "measurements.json")
    output = {}
    for case, pick in choices().items():
        row = result["attempts"][result["selected"][case]]
        if len(row["collections"]) != 2:
            continue
        group, name = result["selected"][case].split("-", 1)
        race = root / group / name / (ROAD + "-player")
        photos = timeline(parsed(race, "packets.jsonl"))
        audit = read(race.parent / "player-audit.json")
        assert (
            audit["book"] == read(study / "builds.json")[case]["notebook"]
            and audit["complete"]
        )
        windows = row["pictures_at_pickup"]["trial"]
        start = pick["frame"]
        contact = row["collections"][-1]["frame"]
        approach = next(
            r
            for r in read(study / "approaches.json")[case.split("-")[0] + "-life"]
            if r["target"] == "trailing" and r["frame"] == start
        )
        speed = approach["scroll"][0]
        stripe = approach["stripe"]

        def mask_at(frame):
            raw = (race / "pictures" / (photos[frame] + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == photos[frame]
            colors = agent.race_colors(agent.track_image(raw))
            return agent.confirmed_road_edges(colors.hazards, colors.mixed)

        masks = {}
        x, y, _ = windows[str(contact)]["car"]
        lateral = ceil((abs(x - stripe) - 7) / 6)
        # When the road scrolls at least as fast as a down input, interleaving
        # vertical moves cannot improve the best possible final source row.
        assert speed >= agent.TRACK_SPEED
        highest_possible_source_top = floor(y - speed * (contact - start + lateral)) - 9
        route = []
        for landing in range(contact + 1, max(map(int, windows)) + 1):
            x, y, _ = windows[str(landing)]["car"]
            deciding = 4 * ((landing - 1) // 4 - 1)
            readings = []
            for frame in (start, deciding):
                if frame not in masks:
                    masks[frame] = mask_at(frame)
                ref = y - (landing - frame) * speed
                box = (x - 9, floor(ref) - 9, x + 9, ceil(ref) + 9)
                pictured = (
                    box[0] >= 0 and box[1] >= 0 and box[2] <= 256 and box[3] <= 256
                )
                clear = not masks[frame].crop(box).getbbox() if pictured else None
                readings.append(
                    dict(
                        frame=frame,
                        image=photos[frame],
                        box=list(box),
                        pictured=pictured,
                        clear=clear,
                    )
                )
            route.append(
                dict(
                    landing=landing,
                    center=[x, y],
                    image=photos[landing],
                    initial=readings[0],
                    deciding=readings[1],
                )
            )
            if abs(x - stripe) <= 7:
                break
        assert abs(x - stripe) <= 7
        prior_keys = pick["programs"]
        output[case] = dict(
            start=start,
            contact=contact,
            first_returned=landing,
            minimum_lateral_ticks=lateral,
            best_possible_final_top_in_initial_camera=highest_possible_source_top,
            last_diagnostic_request=start + 4 * (len(prior_keys) - 1),
            route=route,
        )
    return output


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("recordings", "study", "entrant", "kit", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = run(
        *[getattr(a, k).resolve() for k in ("recordings", "study", "entrant", "kit")]
    )
    if a.check:
        assert data == json.loads(a.output.read_bytes())
    else:
        a.output.write_text(json.dumps(data, indent=2) + "\n")
    for case, row in data.items():
        print(
            case,
            row["contact"],
            row["first_returned"],
            row["minimum_lateral_ticks"],
            row["best_possible_final_top_in_initial_camera"],
            [
                (r["landing"], r["initial"]["pictured"], r["deciding"]["clear"])
                for r in row["route"]
            ],
        )
