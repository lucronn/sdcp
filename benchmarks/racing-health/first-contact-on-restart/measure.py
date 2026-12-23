"""Verify the clocks, single changed input, photographed approach and affected life."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median

from experiment import CASES, HERE, PARENT, ROAD, SEED, read
from observe import inspect
from probe_results import timeline
from register import choices
from score import cards, inspect_race, keys_at, parsed, steering

sys.path.insert(0, str(HERE.parent / "refill-reach"))
from reach import KEYS, accepted, safe_paths


def attempts(root):
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").exists() else []
    for case in CASES:
        yield "first", case, root / "first" / case
        if case in repeats:
            yield "repeat", case, root / "repeat" / case


def picture(race, key, agent):
    data = (race / "pictures" / (key + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == key
    return agent.track_image(data)


def small_blue_squares(colors, agent):
    boxes = agent.component_boxes(agent.race_pickups_under_score(colors.pickups))
    return [
        b
        for b in boxes
        if 5 <= b[2] - b[0] <= 10
        and 5 <= b[3] - b[1] <= 10
        and colors.pickups.crop(
            (
                (b[0] + b[2]) // 2 - 2,
                (b[1] + b[3]) // 2 - 2,
                (b[0] + b[2]) // 2 + 2,
                (b[1] + b[3]) // 2 + 2,
            )
        ).getextrema()
        == (255, 255)
    ]


def reachable(race, target, agent):
    frame = target["frame"]
    packets = {
        p["frame"]: p
        for p in parsed(race, "packets.jsonl")
        if p["frame"] in (frame - 4, frame)
    }
    old, now = (
        agent.race_colors(picture(race, packets[t]["image"], agent))
        for t in (frame - 4, frame)
    )
    assert packets[frame]["image"] == target["image"]
    scroll = agent.road_shift(
        agent.road_marks(old.hazards), agent.road_marks(now.hazards), 4, 256
    )
    assert scroll and scroll[1] >= 2
    stripe = agent.scoring_stripe_center(now.line)
    car = agent.track_player(now.car, now.filled)
    queue = [accepted(packets[frame]["program"], t) for t in range(frame, frame + 4)]
    mask = agent.confirmed_road_edges(now.hazards, now.mixed)
    found = []
    previous = small_blue_squares(old, agent)
    for box in small_blue_squares(now, agent):
        shift = 4 * scroll[0]
        if not any(
            max(
                abs(a - b - d)
                for a, b, d in zip(box, other, (0, shift, 0, shift), strict=True)
            )
            <= 2
            for other in previous
        ):
            continue
        committed, route = safe_paths(mask, car, queue, scroll[0], box, stripe)
        found.append(
            {
                "box": list(box),
                "committed_clear": all(step["clear"] for step in committed),
                "route": route,
            }
        )
    return {
        "frame": frame,
        "speed": list(scroll),
        "car": list(car),
        "stripe": stripe,
        "committed_keys": queue,
        "pictured_squares": found,
    }


def window(race, target, agent, reader):
    images = timeline(parsed(race, "packets.jsonl"))
    result = {}
    for frame in range(target["frame"] - 4, target["effect"] + 41):
        key = images.get(frame)
        if not key:
            continue
        board = picture(race, key, agent)
        scene, points = reader(board)
        sample = {"image": key, "scene": scene, "score": points}
        if scene == "racing":
            c = agent.race_colors(board)
            car = agent.track_player(c.car, c.filled)
            if car:
                x, y, _ = car
                filled = int(
                    median(
                        sum(
                            bool(c.filled.getpixel((cx, cy)))
                            for cy in range(max(0, y - 8), min(256, y + 8))
                        )
                        for cx in range(max(0, x - 2), min(256, x + 3))
                    )
                )
                inner = (x - 8, y - 8, x + 8, y + 8)
                pad = (x - 12, y - 12, x + 12, y + 12)
                fully_pictured = min(pad[:2]) >= 0 and max(pad[2:]) <= 256
                sample.update(
                    car=[x, y],
                    filled_rows=filled,
                    orange_pixels=c.hazards.crop(inner).histogram()[255],
                    clear=fully_pictured and c.hazards.crop(pad).getbbox() is None,
                )
        result[str(frame)] = sample
    return result


def clear_gauge(windows, start):
    limit = min(max(map(int, rows)) for rows in windows.values())
    for t in range(start, limit - 1):
        if all(
            all(rows.get(str(k), {}).get("clear", False) for k in range(t, t + 3))
            for rows in windows.values()
        ):
            return {
                "frame": t,
                "filled_rows": {
                    name: [rows[str(k)]["filled_rows"] for k in range(t, t + 3)]
                    for name, rows in windows.items()
                },
            }
    return None


def life_end(record, index):
    if index < len(record["cards"]):
        return {
            "frame": record["crash_frames"][index],
            "score": record["cards"][index],
            "crashed": True,
        }
    assert index == len(record["cards"]) and record["final"] is not None
    return {"frame": 2400, "score": record["final"], "crashed": False}


def compare_route(race, opening):
    frame = opening["frame"]
    path = opening["routes"]["free_after_queue"]["path"]
    planned = [KEYS[index] for index in path]
    programs = {
        packet["frame"]: packet["program"]
        for packet in parsed(race, "packets.jsonl")
        if frame <= packet["frame"] < frame + len(path)
    }
    actual = [accepted(programs[t - t % 4], t) for t in range(frame, frame + len(path))]
    difference = next(
        (i for i, (a, b) in enumerate(zip(planned, actual, strict=True)) if a != b),
        None,
    )
    return {
        "planned": planned,
        "accepted": actual,
        "matched_ticks": len(path) if difference is None else difference,
        "first_different_picture_tick": None
        if difference is None
        else frame + difference + 1,
    }


def measure(root, original, control, kit):
    sys.path[:0] = [str(control), str(kit)]
    import agent
    from race_score import read_race_score

    builds = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["control"]["agent"]
    )
    targets = choices(original)
    assert targets == read(HERE / "choices.json")
    openings = read(HERE / "clearance.json")
    labels = read(HERE / "labels.json")
    old = inspect_race(
        original.parent,
        "release",
        builds["control"],
        labels,
        agent,
        read_race_score,
        road=ROAD,
        seed=SEED,
    )
    expected = read(PARENT / "results.json")["fresh"]["roads"][ROAD]["release"]
    assert old == {k: expected[k] for k in old} and old["complete"]
    used = {c["score_crop"] for c, _ in cards(original)}
    runs = {}
    selected = {}
    for group, case, folder in attempts(root):
        host = read(folder / "host.json")
        assert (host["case"], host["os"], host["machine"]) == (case, "Linux", "x86_64")
        assert (
            host["stage"]["verified_files"] == 102
            and host["stage"]["notebook"] == builds["control"]["notebook"]
        )
        assert read(folder / "builds.json") == {"player": builds[case]}
        race = folder / (ROAD + "-player")
        row = inspect_race(
            folder,
            "player",
            builds[case],
            labels,
            agent,
            read_race_score,
            road=ROAD,
            seed=SEED,
        )
        assert row["layout"] == old["layout"]
        used.update(c["score_crop"] for c, _ in cards(race))
        comparison = steering(original, race)
        row["comparison"] = comparison
        turns = parsed(race, "turns.jsonl")
        ordinary = inspect(race, "player", replay_only=True)
        diffs = []
        for base, actual in zip(ordinary["choices"], turns, strict=True):
            assert (base["frame"], base["image"]) == (
                actual["frame"],
                actual["image_sha256"],
            )
            if base["choice"] != [actual["tool"], actual["params"]]:
                diffs.append(actual["frame"])
        row["changed_replies_on_own_camera"] = diffs
        if case == "control":
            row["eligible"] = (
                row["complete"]
                and not diffs
                and comparison["differing_pictures"]
                == comparison["differing_requests"]
                == 0
            )
        else:
            t = targets[case]
            f = t["frame"]
            idx = t["life"] - 1
            reply = next((k for k in turns if k["frame"] == f), {})
            program = keys_at(race, f)
            row["accepted"] = {
                "request": f,
                "first_possible_picture": t["effect"],
                "keys": program,
            }
            row["eligible"] = bool(
                row["complete"]
                and diffs == [f]
                and reply.get("image_sha256") == t["image"]
                and [reply.get("tool"), reply.get("params")] == t["replacement"]
                and program == t["replacement_keys"]
                and comparison["first_different_request"] == f
                and comparison["matched_prior_requests"] == f // 4 - 1
                and comparison["matched_prior_pictures"] >= t["effect"] - 1
                and row["cards"][:idx] == old["cards"][:idx]
                and row["crash_frames"][:idx] == old["crash_frames"][:idx]
            )
            if row["eligible"]:
                before, after = life_end(old, idx), life_end(row, idx)
                row["life"] = {
                    "number": t["life"],
                    "original": before,
                    "changed": after,
                    "longer_and_higher": after["frame"] > before["frame"]
                    and after["score"] > before["score"],
                }
                windows = {
                    name: window(path, t, agent, read_race_score)
                    for name, path in (("original", original), ("changed", race))
                }
                row["windows"] = windows
                contact = targets[case.removeprefix("escape-")]["effect"]
                row["first_clear"] = {
                    name: clear_gauge({name: w}, contact) for name, w in windows.items()
                }
                row["first_joint_clear"] = clear_gauge(windows, contact)
                row["reachable_from_request"] = reachable(original, t, agent)
                opening = openings[case.removeprefix("escape-")][-1]
                assert opening["frame"] == f and opening["image"] == t["image"]
                row["one_second_route"] = compare_route(race, opening)
        selected[case] = group + "-" + case
        runs[selected[case]] = row
    assert used == set(labels)
    comparable = all(runs[k]["eligible"] for k in selected.values())
    shared_gauges = {}
    if comparable:
        for life in ("first", "fifth"):
            omission = runs[selected[life]]["windows"]
            outward = runs[selected["escape-" + life]]["windows"]
            shared_gauges[life] = clear_gauge(
                {
                    "selected": omission["original"],
                    "neutral": omission["changed"],
                    "left": outward["changed"],
                },
                targets[life]["effect"],
            )
    return {
        "original": old,
        "attempts": runs,
        "selected": selected,
        "comparable": comparable,
        "shared_gauges": shared_gauges,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("recordings", "original", "control", "kit"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    results = measure(
        *(
            getattr(args, k).resolve()
            for k in ("recordings", "original", "control", "kit")
        )
    )
    if args.check:
        assert results == read(HERE / "measurements.json")
    else:
        (HERE / "measurements.json").write_text(json.dumps(results, indent=2) + "\n")
    print("Comparable", results["comparable"])
    for case, k in results["selected"].items():
        row = results["attempts"][k]
        print(
            case,
            row["eligible"],
            row["best"],
            row.get("life"),
            row.get("first_joint_clear"),
        )
