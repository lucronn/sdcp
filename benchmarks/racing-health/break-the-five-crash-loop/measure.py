"""Rebuild both practice entries, check native audits and apply the registered score decision."""

from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from camera_rule import HEALTH, HERE, stock_reader, trace

PREVIOUS = HEALTH / "one-more-outward-tick"
sys.path.insert(0, str(PREVIOUS))
from practice_pair import ROLES, audit, pair, prepare, read
from pair import save
from race_archives import unpack_archive
from score import parsed


def approach(folder, road, comparison):
    """Read the car and displayed score around each driver's actual first crash."""
    import agent
    from race_score import read_race_score

    observed = {}
    reference_crash = comparison["release"]["crash_frames"][0]
    first = comparison["camera"]["first_different_request"]
    for role in ROLES:
        race = folder / (road + "-" + role)
        photos = {
            round(t * 20): key
            for p in parsed(race, "packets.jsonl")
            for t, key in p["frames"]
        }
        crashes = comparison[role]["crash_frames"]
        centers = {reference_crash, *crashes[:1]}
        if first is not None:
            centers.update((first, first + 4))
        ticks = sorted(
            {
                t
                for center in centers
                for t in range(center - 3, center + 5)
                if t in photos
            }
        )
        records = []
        for tick in ticks:
            key = photos[tick]
            raw = (race / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            image = agent.track_image(raw)
            scene, points = read_race_score(image)
            colors = agent.race_colors(image)
            car = (
                agent.track_player(colors.car, colors.filled)
                if scene == "racing"
                else None
            )
            records.append(
                dict(
                    frame=tick,
                    image=key,
                    scene=scene,
                    score=points,
                    car=list(car) if car else None,
                )
            )
        observed[role] = records
    return observed


def decision(attempts, courses):
    names = [*courses["primary"], *courses["unseen"]]
    assert set(attempts["first"]) == set(names)
    repeats = attempts.get("repeat", {})
    incomplete = {n for n, row in attempts["first"].items() if not row["complete"]}
    if set(repeats) != incomplete:
        raise ValueError("A missing repeat or a repeat of a clock-complete race")
    chosen = {n: ("repeat" if n in repeats else "first") for n in names}
    rows = {n: attempts[group][n] for n, group in chosen.items()}
    target, clean = rows["corner2"], rows["width06"]
    reference, trial = (target[r] for r in ROLES)
    end = trial["crash_frames"][0] if trial["crash_frames"] else 2400
    points = trial["cards"][0] if trial["cards"] else trial["final"]
    fresh = {n: rows[n] for n in courses["unseen"]}
    changed = [
        n
        for n, r in fresh.items()
        if r["eligible"] and r["camera"]["first_different_request"] is not None
    ]

    def fewer(row):
        return len(row["trial"]["crash_frames"]) < len(row["release"]["crash_frames"])

    gains = [
        n
        for n in changed
        if fewer(rows[n]) or rows[n]["trial"]["best"] > rows[n]["release"]["best"]
    ]
    old = set(read(PREVIOUS / "earlier-layouts.json"))
    for entries in read(PREVIOUS / "measurements.json")["attempts"].values():
        old.update(row["release"]["layout"] for row in entries.values())
    new = [r["release"]["layout"] for r in fresh.values()]
    checks = dict(
        comparable=all(r["eligible"] for r in rows.values()),
        independent_layouts=len(set(new)) == len(new) and old.isdisjoint(new),
        repeated_control=reference["cards"] == [114] * 5
        and reference["crash_frames"] == [435, 867, 1299, 1731, 2163],
        recognized_target=target["camera"]["first_different_request"] == 428,
        later_better_first_life=end > 435 and points > 114,
        fewer_target_crashes=fewer(target),
        clean_reference=all(
            clean[r]["best"] == 680 and not clean[r]["crash_frames"] for r in ROLES
        ),
        other_roads_hold=all(
            r["trial"]["best"] >= r["release"]["best"]
            and len(r["trial"]["crash_frames"]) <= len(r["release"]["crash_frames"])
            for n, r in rows.items()
            if n != "corner2"
        ),
        fresh_gain=bool(gains),
    )
    return dict(
        chosen=chosen,
        prior_layouts=len(old),
        fresh_changed=changed,
        fresh_improved=gains,
        target_first_life=dict(frame=end, points=points),
        checks=checks,
        qualifies_for_stock=all(checks.values()),
    )


def measure(archives, source, kit):
    manifest = read(HERE / "archives.json")
    courses = read(HERE / "courses.json")
    seeds = {**courses["primary"], **courses["unseen"]}
    labels = read(HERE / "score-labels.json")
    assert set(manifest) <= {"first", "repeat"} and set(manifest["first"]) == set(seeds)
    attempts = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        players = root / "players"
        prepare(players, source, kit, study=HERE)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        compare = partial(trace, stock=stock_reader(players / "release"))
        for group, entries in manifest.items():
            attempts[group] = {}
            for name, entry in entries.items():
                with TemporaryDirectory(dir=root) as temp:
                    folder = Path(temp) / name
                    unpack_archive(entry, archives / entry["asset"], folder)
                    audit(folder, name, players, study=HERE)
                    order = (
                        list(reversed(ROLES))
                        if list(seeds).index(name) % 2 == 0
                        else list(ROLES)
                    )
                    row = pair(
                        folder,
                        name,
                        seeds[name],
                        labels,
                        order=order,
                        expected_run=entry["run"],
                        study=HERE,
                        trace=compare,
                    )
                    if name == "corner2" and row["complete"]:
                        row["approach"] = approach(folder, name, row)
                    attempts[group][name] = row
                    print(
                        group,
                        name,
                        row["eligible"],
                        [(row[r]["best"], len(row[r]["crash_frames"])) for r in ROLES],
                        flush=True,
                    )
    return dict(attempts=attempts, qualification=decision(attempts, courses))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("archives", "source", "kit"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = measure(args.archives.resolve(), args.source.resolve(), args.kit.resolve())
    path = HERE / "measurements.json"
    if args.write:
        save(path, result)
    elif result != read(path):
        raise ValueError(
            "The independent camera replay differs from the published measurements"
        )
    print(result["qualification"])
