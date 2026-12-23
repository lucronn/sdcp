"""Replan each actually executed double-pickup reply from that decision's own camera."""

from argparse import ArgumentParser
import json
from math import floor, ceil
from pathlib import Path
import sys

from pair_exposure import crossing, pairs, solid_squares


def recheck_path(mask, car, directions, speed, squares, reach):
    x, y = car[:2]
    touched = [None, None]
    blocked = []
    for elapsed, move in enumerate(directions, 1):
        x, y = reach.translate(x, y, move)
        row = y - elapsed * speed
        footprint = x - 9, floor(row) - 9, x + 9, ceil(row) + 9
        if (
            min(footprint[:2]) < 0
            or max(footprint[2:]) > 256
            or mask.crop(footprint).getbbox()
        ):
            blocked.append(elapsed)
        for i, (l, t, r, b) in enumerate(squares):
            overlaps = min(x + 8, r) - max(x - 8, l), min(row + 8, b) - max(row - 8, t)
            if touched[i] is None and min(overlaps) >= 0 and max(overlaps) >= 4:
                touched[i] = dict(elapsed=elapsed, overlaps=overlaps)
    return dict(blocked=blocked, contacts=touched)


def run(recordings, study, driver, kit):
    sys.path[:0] = [str(p) for p in (study, driver, kit)]
    from experiment import HERE, ROAD, choices, read
    import agent, reach

    output = {}
    measured = read(HERE / "measurements.json")
    for case, pick in choices().items():
        row = measured["attempts"][measured["selected"][case]]
        if len(row["collections"]) != 2:
            continue
        group, role = measured["selected"][case].split("-", 1)
        race = recordings / group / role / (ROAD + "-player")
        assert (
            read(race / "practice.json")["notebook_sha256"]
            == read(HERE / "builds.json")[case]["notebook"]
        )
        start = pick["frame"]
        steps = []
        for packet, unpack in reach.load_packets(race):
            tick = packet["frame"]
            if tick < start - 4 or tick >= start + 4 * len(pick["programs"]):
                continue
            obs = unpack()
            c = agent.race_colors(agent.track_image(obs.image))
            marks = agent.road_marks(c.hazards)
            blue = solid_squares(agent, c.pickups)
            if tick >= start:
                match = agent.road_shift(old_marks, marks, 4, 256)
                car = agent.track_player(c.car, c.filled)
                stripe = agent.scoring_stripe_center(c.line)
                seen = (
                    list(pairs(blue, old_blue, match[0], 4, stripe))
                    if match and match[1] >= 2 and car and stripe is not None
                    else []
                )
                record = dict(
                    frame=tick,
                    image=packet["image"],
                    car=car,
                    matched_pairs=len(seen),
                    accepted=pick["programs"][(tick - start) // 4],
                )
                if len(seen) == 1:
                    lead, tail = seen[0]
                    queue = [
                        reach.accepted(obs.program, f) for f in range(tick, tick + 4)
                    ]
                    mask = agent.confirmed_road_edges(c.hazards, c.mixed)
                    committed, route = reach.safe_paths(
                        mask, car, queue, match[0], tail, stripe
                    )
                    answer = (
                        [reach.KEYS[m] for m in route["moves"][:4]] if route else []
                    )
                    answer += [[]] * (4 - len(answer))
                    if tick == start:
                        first_plan = list(route["moves"])
                    remaining = first_plan[tick - start :]
                    retained = recheck_path(
                        mask,
                        car,
                        [reach.KEYS.index(k) for k in queue] + remaining,
                        match[0],
                        (lead, tail),
                        reach,
                    )
                    retained_keys = [reach.KEYS[m] for m in remaining[:4]]
                    retained_keys += [[]] * (4 - len(retained_keys))
                    retained["matches_registered_reply"] = (
                        retained_keys == record["accepted"]
                    )
                    first = (
                        crossing(
                            lead,
                            route,
                            committed[-1]["center"],
                            4,
                            match[0],
                            stripe,
                            reach,
                        )
                        if route
                        else None
                    )
                    record.update(
                        lead=list(lead),
                        tail=list(tail),
                        queue=queue,
                        clear_queue=all(t["clear"] for t in committed),
                        route=route,
                        first=first,
                        recomputed=answer if route else None,
                        retained=retained,
                        budget=agent.racing_detour_budget(car[2]),
                    )
                record["same_reply"] = record.get("recomputed") == record["accepted"]
                steps.append(record)
            old_marks, old_blue = marks, blue
        assert len(steps) == len(pick["programs"])
        output[case] = steps
    return output


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for k in ("recordings", "study", "driver", "kit", "output"):
        parser.add_argument(k, type=Path)
    parser.add_argument("--check", action="store_true")
    a = parser.parse_args()
    out = run(
        *(getattr(a, k).resolve() for k in ("recordings", "study", "driver", "kit"))
    )
    text = json.dumps(out, indent=2) + "\n"
    if a.check:
        assert a.output.read_text() == text
    else:
        a.output.write_text(text)
    for case, rows in out.items():
        print(
            case,
            [
                (
                    r["frame"],
                    r["matched_pairs"],
                    r["same_reply"],
                    r.get("clear_queue"),
                    r.get("recomputed"),
                )
                for r in rows
            ],
        )
