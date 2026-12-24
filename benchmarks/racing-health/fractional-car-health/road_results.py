"""Rebuild the two contestants, replay each native audit and apply the registered road criteria."""

from argparse import ArgumentParser
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from math import ceil
from statistics import median
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
PREVIOUS = HEALTH / "break-the-five-crash-loop"
sys.path.insert(0, str(PREVIOUS))
from measure import ROLES, audit, prepare, read, save, unpack_archive
from practice_pair import picture_storage
from score import inspect_race, keys_at, parsed, steering
from swap_race_cameras import action, camera


def planner_costs(frames, tick, outcomes):
    """Restore one cost at a time to its old value on the selected driver's history."""
    import agent

    observed = outcomes["release_trial"]["readings"]
    if len(observed) != 1 or not observed[0]["binary"]:
        return None
    old = observed[0]["binary"][2]
    new = observed[0]["fractional"][2]
    if (
        new == old
        or outcomes["release_trial"]["reply"] == outcomes["release_release"]["reply"]
    ):
        return None
    functions = {
        "detour_ticks": "racing_detour_budget",
        "pickup_value": "racing_refill_need",
    }
    values = {
        k: [getattr(agent, f)(old), getattr(agent, f)(new)]
        for k, f in functions.items()
    }
    variants = {}
    for names in (("detour_ticks",), ("pickup_value",), tuple(functions)):
        driver = agent.Agent()
        with patch.object(
            agent, "fractional_car_health", lambda image, car, hazards: car
        ):
            for t in range(4, tick, 4):
                action(driver, *frames(t))
        used = []

        def restore_cost(name):
            original = getattr(agent, functions[name])

            def evaluate(fill):
                if fill == new:
                    used.append(name)
                    return original(old)
                return original(fill)

            return evaluate

        with ExitStack() as stack:
            for name in names:
                stack.enter_context(
                    patch.object(agent, functions[name], restore_cost(name))
                )
            reply = action(driver, *frames(tick))
        variants["+".join(names)] = dict(used=used, reply=reply)
    return dict(values=values, restored=variants)


def first_turn(races, comparison):
    """Separate the current reading from the two policies' accumulated histories."""
    import agent

    tick = comparison["first_different_request"]
    if tick is None:
        return None
    if (
        comparison["matched_prior_requests"] != tick // 4 - 1
        or comparison["matched_prior_pictures"] < tick
    ):
        return None
    records = {
        r: {
            p["frame"]: [p["tool"], p["params"]]
            for p in parsed(races[r], "turns.jsonl")
        }
        for r in ROLES
    }
    if any(tick not in records[r] for r in ROLES):
        return None
    frames = camera(races["release"])
    normal = agent.fractional_car_health

    def binary(image, player, hazards):
        return player

    outcomes = {}
    for history in ROLES:
        for current in ROLES:
            driver = agent.Agent()
            with patch.object(
                agent, "fractional_car_health", normal if history == "trial" else binary
            ):
                for t in range(4, tick, 4):
                    packet, catalog = frames(t)
                    assert action(driver, packet, catalog) == records[history][t]
            observed = []

            def reading(image, player, hazards):
                value = normal(image, player, hazards)
                observed.append(
                    dict(
                        binary=list(player) if player else None,
                        fractional=list(value) if value else None,
                    )
                )
                return value if current == "trial" else player

            packet, catalog = frames(tick)
            with patch.object(agent, "fractional_car_health", reading):
                reply = action(driver, packet, catalog)
            if history == current:
                assert reply == records[history][tick]
            outcomes[history + "_" + current] = dict(reply=reply, readings=observed)
    keys = {r: keys_at(races[r], tick) for r in ROLES}
    offsets = (
        [
            i
            for i, (a, b) in enumerate(zip(keys["release"], keys["trial"], strict=True))
            if a != b
        ]
        if all(keys.values())
        else []
    )
    image_key = sha256(packet["image"]).hexdigest()
    return dict(
        frame=tick,
        image=image_key,
        accepted=keys,
        crossed=outcomes,
        planner_costs=planner_costs(frames, tick, outcomes),
        first_changed_key_offset=offsets[0] if offsets else None,
        aligned=bool(offsets)
        and comparison["picture_at_request"] == [image_key, image_key]
        and comparison["matched_prior_pictures"] >= tick + 4 + offsets[0],
    )


def common_camera_latency(races):
    """Summarize the observed relay latency up to the first unequal picture or program."""
    times = {r: [] for r in ROLES}
    for a, b in zip(*(parsed(races[r], "turns.jsonl") for r in ROLES)):
        if (a["frame"], a["image_sha256"]) != (b["frame"], b["image_sha256"]):
            break
        for role, turn in zip(ROLES, (a, b), strict=True):
            times[role].append(turn["relay_ms"])
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            break
    size = len(times["release"])
    if not size:
        return {"matched_pictures": 0}
    return dict(
        matched_pictures=size,
        **{
            role: {
                "median_ms": median(values),
                "p95_ms": sorted(values)[ceil(0.95 * size) - 1],
            }
            for role, values in times.items()
        },
    )


def read_pair(folder, name, seed, labels, expected_host, order, *, study=HERE):
    import agent
    from race_score import read_race_score

    host = read(folder / "host.json")
    assert (host["os"], host["machine"]) == expected_host
    assert host["order"] == order and host["stage"]["verified_files"] == 102
    assert host["stage"]["notebook"] == read(study / "release.json")["notebook"]
    builds = read(study / "builds.json")
    roles = {
        r: inspect_race(
            folder, r, builds[r], labels, agent, read_race_score, road=name, seed=seed
        )
        for r in ROLES
    }
    races = {r: folder / (name + "-" + r) for r in ROLES}
    assert roles["release"]["layout"] == roles["trial"]["layout"]
    observed = steering(*races.values())
    complete = all(r["complete"] for r in roles.values())
    first = first_turn(races, observed) if complete else None
    aligned = (
        first["aligned"]
        if first
        else (
            observed["first_different_request"] is None
            and observed["differing_pictures"] == 0
        )
    )
    return dict(
        seed=seed,
        order=order,
        **roles,
        camera=observed,
        common_camera_relay=common_camera_latency(races),
        first_turn=first,
        eligible=complete and aligned,
        complete=complete,
    )


def qualification(attempts, courses, *, extra_studies=()):
    names = list(courses["primary"]) + list(courses["unseen"])
    assert set(attempts["first"]) == set(names)
    repeats = attempts.get("repeat", {})
    assert set(repeats) == {
        n for n, v in attempts["first"].items() if not v["complete"]
    }
    chosen = {n: ("repeat" if n in repeats else "first") for n in names}
    rows = {n: attempts[g][n] for n, g in chosen.items()}
    known = set(read(HEALTH / "one-more-outward-tick/earlier-layouts.json"))
    for study in (HEALTH / "one-more-outward-tick", PREVIOUS, *extra_studies):
        for group in read(study / "measurements.json")["attempts"].values():
            known.update(v["release"]["layout"] for v in group.values())
    new = {rows[n]["release"]["layout"] for n in courses["unseen"]}

    def diff(row):
        a, b = (row[r] for r in ROLES)
        return dict(
            best=b["best"] - a["best"],
            total=b["total"] - a["total"],
            crashes=len(b["crash_frames"]) - len(a["crash_frames"]),
        )

    deltas = {n: diff(row) for n, row in rows.items()}
    impaired = [
        n
        for n, d in deltas.items()
        if d["total"] < 0 or d["best"] < 0 or d["crashes"] > 0
    ]
    improved = [
        n
        for n in courses["unseen"]
        if rows[n]["eligible"]
        and rows[n]["first_turn"]
        and (
            deltas[n]["total"] > 0 or deltas[n]["best"] > 0 or deltas[n]["crashes"] < 0
        )
    ]
    ref = rows["corner2"]["release"]
    clean = rows["width06"]
    checks = dict(
        comparable=all(v["eligible"] for v in rows.values()),
        new_layouts=len(new) == len(courses["unseen"]) and not new & known,
        repeated_target=ref["cards"] == [114] * 5 and ref["total"] == 635,
        target_improved=deltas["corner2"]["total"] > 0
        and deltas["corner2"]["crashes"] < 0,
        other_roads_hold=all(n == "corner2" for n in impaired),
        clean_reference=all(
            clean[r]["total"] == 680 and not clean[r]["crash_frames"] for r in ROLES
        ),
        fresh_improvement=bool(improved),
    )
    return dict(
        chosen=chosen,
        deltas=deltas,
        impaired=impaired,
        fresh_improved=improved,
        prior_layouts=len(known),
        checks=checks,
        qualifies_for_stock=all(checks.values()),
    )


def measure(archives, source, kit, *, study=HERE, decision=qualification, inspect_trial=None):
    manifest = read(study / "archives.json")
    courses = read(study / "courses.json")
    seeds = {**courses["primary"], **courses["unseen"]}
    labels = read(study / "score-labels.json")
    attempts = {}
    with TemporaryDirectory() as tmp:
        players = Path(tmp) / "players"
        prepare(players, source, kit, study=study)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        for group, entries in manifest.items():
            attempts[group] = {}
            for n, entry in entries.items():
                with TemporaryDirectory(dir=tmp) as temp:
                    folder = Path(temp) / n
                    unpack_archive(entry, archives / entry["asset"], folder)
                    assert str(read(folder / "host.json")["run"]) == str(entry["run"])
                    audit(folder, n, players, study=study)
                    order = list(
                        ROLES[::-1] if list(seeds).index(n) % 2 == 0 else ROLES
                    )
                    row = read_pair(
                        folder,
                        n,
                        seeds[n],
                        labels,
                        ("Linux", "x86_64"),
                        order,
                        study=study,
                    )
                    row["storage"] = picture_storage(
                        {r: folder / (n + "-" + r) for r in ROLES}
                    )
                    if inspect_trial is not None:
                        row["trial_observations"] = inspect_trial(folder / (n + "-trial"))
                    attempts[group][n] = row
                    print(
                        group,
                        n,
                        row["eligible"],
                        [(row[r]["total"], len(row[r]["crash_frames"])) for r in ROLES],
                        flush=True,
                    )
    return dict(attempts=attempts, qualification=decision(attempts, courses))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("archives", "source", "kit"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    result = measure(a.archives.resolve(), a.source.resolve(), a.kit.resolve())
    if a.write:
        save(HERE / "measurements.json", result)
    elif read(HERE / "measurements.json") != result:
        raise ValueError("Native race measurements differ")
    print(result["qualification"])
