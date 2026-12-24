"""Rebuild both players, restore one paired recording at a time and check the registered score decision."""

from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from practice_pair import HERE, ROLES, audit, pair, prepare, read
from pair import save
from race_archives import unpack_archive


def qualification(attempts, courses):
    names = [*courses["primary"], *courses["unseen"]]
    chosen = {
        n: ("repeat" if n in attempts.get("repeat", {}) else "first") for n in names
    }
    selected = {n: attempts[group][n] for n, group in chosen.items()}
    for name in attempts.get("repeat", {}):
        if attempts["first"][name]["complete"]:
            raise ValueError("Only an incomplete pair qualifies for a repeat")
    fresh = {n: selected[n] for n in courses["unseen"]}
    target = selected["width05"]
    clean = selected["width06"]

    def first_life(row):
        return (
            (row["crash_frames"][0], row["cards"][0])
            if row["cards"]
            else (2400, row["final"])
        )

    def crash_delta(row):
        return len(row["trial"]["crash_frames"]) - len(row["release"]["crash_frames"])

    target_end, target_points = first_life(target["trial"])
    exposed = [
        n
        for n, r in fresh.items()
        if r["eligible"] and r["camera"]["first_different_request"] is not None
    ]
    gains = [
        n
        for n in exposed
        if fresh[n]["trial"]["best"] > fresh[n]["release"]["best"]
        or crash_delta(fresh[n]) < 0
    ]
    known = set(read(HERE / "earlier-layouts.json"))
    layouts = [r["release"]["layout"] for r in fresh.values()]
    checks = dict(
        all_pairs_comparable=all(r["eligible"] for r in selected.values()),
        new_layouts=len(set(layouts)) == len(layouts) and known.isdisjoint(layouts),
        target_reference=first_life(target["release"]) == (1108, 313),
        target_first_life=target_end > 1108
        and target_points is not None
        and target_points >= 346
        and len(target["trial"]["crash_frames"]) <= 1,
        clean_reference=all(
            clean[r]["best"] == 680 and not clean[r]["crash_frames"] for r in ROLES
        ),
        fresh_scores_hold=all(
            r["trial"]["best"] >= r["release"]["best"] for r in fresh.values()
        ),
        fresh_crashes_hold=all(crash_delta(r) <= 0 for r in fresh.values()),
        improved_fresh_road=bool(gains),
    )
    totals = {
        role: dict(
            best_points=sum(row[role]["best"] for row in fresh.values()),
            crashes=sum(len(row[role]["crash_frames"]) for row in fresh.values()),
        )
        for role in ROLES
    }
    return dict(
        chosen=chosen,
        fresh_changed=exposed,
        fresh_improved=gains,
        fresh_totals=totals,
        checks=checks,
        qualifies_for_stock=all(checks.values()),
    )


def measure(archives, source, kit):
    courses = read(HERE / "courses.json")
    manifest = read(HERE / "archives.json")
    names = list(courses["primary"]) + list(courses["unseen"])
    seeds = {**courses["primary"], **courses["unseen"]}
    labels = read(HERE / "score-labels.json")
    if set(manifest["first"]) != set(names) or not set(
        manifest.get("repeat", {})
    ).issubset(names):
        raise ValueError("Missing or unregistered road")
    attempts = {}
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        players = root / "players"
        prepare(players, source, kit)
        sys.path[:0] = [str(players / "trial"), str(kit)]
        for group, entries in manifest.items():
            attempts[group] = {}
            for name, entry in entries.items():
                with TemporaryDirectory(dir=root) as temp:
                    folder = Path(temp) / name
                    unpack_archive(entry, archives / entry["asset"], folder)
                    audit(folder, name, players)
                    order = list(ROLES[::-1] if names.index(name) % 2 == 0 else ROLES)
                    attempts[group][name] = pair(
                        folder,
                        name,
                        seeds[name],
                        labels,
                        order=order,
                        expected_run=entry["run"],
                    )
                    row = attempts[group][name]
                    print(
                        group,
                        name,
                        row["eligible"],
                        row["release"]["best"],
                        row["trial"]["best"],
                        flush=True,
                    )
    return dict(attempts=attempts, qualification=qualification(attempts, courses))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("archives", "source", "kit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = measure(args.archives.resolve(), args.source.resolve(), args.kit.resolve())
    target = HERE / "measurements.json"
    if args.write:
        save(target, result)
    elif read(target) != result:
        raise ValueError(
            "Replaying the original cameras produced different measurements"
        )
    print(result["qualification"])
