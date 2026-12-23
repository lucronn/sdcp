"""Verify the delivered steering, ordered cameras, pictured pickups and life scores."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys

from experiment import CASES, HERE, ROAD, SEED, choices, read
from score import cards, inspect_race, keys_at, parsed, steering
from observe import inspect
from pair import save
from probe_results import timeline


def attempts(root):
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").exists() else []
    for name in CASES:
        yield "first", name, root / "first" / name
        if name in repeats:
            yield "repeat", name, root / "repeat" / name


def life_end(race, index):
    if index < len(race["cards"]):
        return dict(
            frame=race["crash_frames"][index], points=race["cards"][index], crashed=True
        )
    assert index == len(race["cards"])
    return dict(frame=2400, points=race["final"], crashed=False)


def pictured_square(candidates, pick, tick, speed):
    left, top, right, bottom = pick["target"]
    dy = round((tick - pick["frame"]) * speed)
    projected = [left, top + dy, right, bottom + dy]
    observed = [
        list(box)
        for box in candidates
        if all(
            abs(edge - expected) <= 2
            for edge, expected in zip(box, projected, strict=True)
        )
    ]
    return projected, observed


def photographed(race, pick, other, speed, agent, score):
    images = timeline(parsed(race, "packets.jsonl"))
    start, end = pick["frame"], pick["contact_frame"]
    result = {}
    for tick in range(start, end + 15):
        if tick not in images:
            continue
        k = images[tick]
        raw = (race / "pictures" / (k + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == k
        board = agent.track_image(raw)
        scene, value = score(board)
        colors = agent.race_colors(board)
        car = (
            agent.track_player(colors.car, colors.filled) if scene == "racing" else None
        )
        candidates = agent.component_boxes(
            agent.race_pickups_under_score(colors.pickups)
        )
        target, boxes = pictured_square(candidates, pick, tick, speed)
        other_target, other_boxes = pictured_square(candidates, other, tick, speed)
        fill = None
        if car is not None:
            x, y, _ = car
            fill = int(
                median(
                    sum(
                        bool(colors.filled.getpixel((col, row)))
                        for row in range(max(0, y - 8), min(256, y + 8))
                    )
                    for col in range(x - 2, x + 3)
                )
            )
        result[str(tick)] = dict(
            image=k,
            scene=scene,
            score=value,
            car=list(car) if car else None,
            filled_rows=fill,
            projected_square=target,
            observed_squares=boxes,
            other_projected_square=other_target,
            other_observed_squares=other_boxes,
        )
    return result


def collections(windows, aimed):
    """Require disappearance at the car, a rise in fill, then a clear view behind it."""
    events = []
    original, trial = windows["original"], windows["trial"]
    for target, prefix in (
        (aimed, ""),
        ("trailing" if aimed == "leading" else "leading", "other_"),
    ):
        observed = prefix + "observed_squares"
        for key, now in trial.items():
            tick = int(key)
            before = trial.get(str(tick - 1))
            reference = original[key][observed]
            if (
                not before
                or not before[observed]
                or now[observed]
                or len(reference) != 1
                or not now["car"]
            ):
                continue
            x, y, _ = now["car"]
            left, top, right, bottom = reference[0]
            # A camera-derived car center can land on either side of a pixel.
            # Keep exact edge contact separate from positive painted overlap.
            overlaps = (
                min(x + 8, right) - max(x - 8, left),
                min(y + 8, bottom) - max(y - 8, top),
            )
            if min(overlaps) < 0:
                continue
            if (
                before["filled_rows"] is None
                or now["filled_rows"] <= before["filled_rows"]
            ):
                continue
            clear = None
            for later in range(tick + 1, max(map(int, trial)) + 1):
                sample = trial[str(later)]
                boxes = original[str(later)][observed]
                if not boxes or sample[observed]:
                    break
                if not sample["car"]:
                    continue
                cx, cy, _ = sample["car"]
                l, t, r, b = boxes[0]
                if cx + 8 < l or cx - 8 > r or cy + 8 < t or cy - 8 > b:
                    clear = later
                    break
            if (
                clear is not None
                and trial[str(clear)]["filled_rows"] > before["filled_rows"]
            ):
                events.append(
                    dict(
                        target=target,
                        frame=tick,
                        clear_view_frame=clear,
                        edge_overlap=list(overlaps),
                        filled_rows_clear=trial[str(clear)]["filled_rows"],
                        filled_rows_before=before["filled_rows"],
                        filled_rows_after=now["filled_rows"],
                    )
                )
    return sorted(events, key=lambda event: event["frame"])


def compare(root, original, entrant, kit):
    sys.path[:0] = [str(entrant), str(kit)]
    import agent
    from race_score import read_race_score

    builds = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["control"]["agent"]
    )
    labels = read(HERE / "labels.json")
    targets = choices()
    assert targets == read(HERE / "choices.json")
    original_result = inspect_race(
        original.parent,
        "trial",
        builds["control"],
        labels,
        agent,
        read_race_score,
        road=ROAD,
        seed=SEED,
    )
    assert original_result["cards"] == [233, 241] and original_result[
        "crash_frames"
    ] == [881, 1784]
    results = {}
    used = {card["score_crop"] for card, _ in cards(original)}
    for group, name, folder in attempts(root):
        host, ids = read(folder / "host.json"), read(folder / "builds.json")
        assert (host["os"], host["machine"], host["case"]) == ("Linux", "x86_64", name)
        assert (
            host["stage"]["notebook"] == builds["control"]["notebook"]
            and host["stage"]["verified_files"] == 102
        )
        assert ids == {"player": builds[name]}
        race = folder / (ROAD + "-player")
        row = inspect_race(
            folder,
            "player",
            builds[name],
            labels,
            agent,
            read_race_score,
            road=ROAD,
            seed=SEED,
        )
        used.update(card["score_crop"] for card, _ in cards(race))
        compare = steering(original, race)
        row["camera_comparison"] = compare
        assert row["layout"] == original_result["layout"]
        normal = inspect(race, "player", replay_only=True)
        turns = parsed(race, "turns.jsonl")
        different = []
        for reply, t in zip(normal["choices"], turns, strict=True):
            assert (reply["frame"], reply["image"]) == (t["frame"], t["image_sha256"])
            if reply["choice"] != [t["tool"], t["params"]]:
                different.append(t["frame"])
        row["changed_from_ordinary_on_own_camera"] = different
        if name == "control":
            row["eligible"] = (
                row["complete"]
                and not different
                and not compare["differing_requests"]
                and not compare["differing_pictures"]
            )
        elif row["complete"]:
            pick = targets[name]
            start = pick["frame"]
            life = 0 if name.startswith("first-") else 1
            programs = pick["programs"]
            turns_by_frame = {t["frame"]: t for t in turns}
            assert turns_by_frame[start]["image_sha256"] == pick["image"]
            allowed = range(start, start + 4 * len(programs), 4)
            seen = [keys_at(race, frame) for frame in allowed]
            assert seen == programs and different and set(different) <= set(allowed)
            original_keys = [keys_at(original, frame) for frame in allowed]
            offset = next(
                i
                for i, (a, b) in enumerate(
                    zip(sum(original_keys, []), sum(seen, []), strict=True)
                )
                if a != b
            )
            effect = start + 5 + offset
            assert (
                compare["first_different_request"] >= start
                and compare["matched_prior_pictures"] >= effect - 1
            )
            assert (
                row["cards"][:life] == original_result["cards"][:life]
                and row["crash_frames"][:life] == original_result["crash_frames"][:life]
            )
            row["eligible"] = True
            row["accepted"] = dict(
                start=start, first_possible_picture=effect, programs=seen
            )
            row["life"] = dict(
                original=life_end(original_result, life), trial=life_end(row, life)
            )
            target_row = next(
                t
                for t in read(HERE / "approaches.json")[
                    ("first" if life == 0 else "second") + "-life"
                ]
                if t["frame"] == start and t["target"] == name.split("-")[1]
            )
            other = next(
                item
                for key, item in targets.items()
                if key != name and key.split("-")[0] == name.split("-")[0]
            )
            x, _, fill = target_row["car"]
            queued_x = target_row["committed_path"][-1]["center"][0]
            stripe = target_row["stripe"]
            planned = target_row["route"]
            row["reserve"] = dict(
                affordable_ticks=agent.racing_detour_budget(fill),
                planned_outbound_ticks_off_stripe=planned["off_stripe_ticks"],
                ordinary_round_trip_estimate=agent.racing_detour_ticks(
                    queued_x, planned["contact_center"][0], stripe
                ),
                applies=agent.price_racing_detour(x, queued_x, stripe),
            )
            row["pictures_at_pickup"] = {
                role: photographed(
                    folder_,
                    pick,
                    other,
                    target_row["scroll"][0],
                    agent,
                    read_race_score,
                )
                for role, folder_ in (("original", original), ("trial", race))
            }
            row["collections"] = collections(
                row["pictures_at_pickup"], name.split("-")[1]
            )
        else:
            row["eligible"] = False
        results[group + "-" + name] = row
    assert used == set(labels)
    selected = {name: group + "-" + name for group, name, _ in attempts(root)}
    return dict(
        original=original_result,
        attempts=results,
        selected=selected,
        comparable=all(results[key]["eligible"] for key in selected.values()),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("root", "original", "entrant", "kit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--check", action="store_true")
    a = cli.parse_args()
    report = compare(
        *(getattr(a, k).resolve() for k in ("root", "original", "entrant", "kit"))
    )
    if a.check:
        assert report == read(HERE / "measurements.json")
    else:
        save(HERE / "measurements.json", report)
    for name, row in report["attempts"].items():
        print(
            name,
            row["eligible"],
            row["crash_frames"],
            row["cards"],
            row["final"],
            row.get("life"),
            flush=True,
        )
