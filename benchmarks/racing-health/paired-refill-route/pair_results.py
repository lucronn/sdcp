"""Check the pictured scores, accepted controls and photographed pickups in each registered race."""

import json
import sys
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from math import ceil
from pathlib import Path
from statistics import median

from trace_pair import HERE, read, scan

sys.path.insert(0, str(HERE.parent / "right-turn-clearance"))
from score import cards, inspect_race, keys_at, parsed, steering

sys.path.insert(0, str(HERE.parent / "refill-reach"))
from refill_results import collections, photographed

sys.path.insert(0, str(HERE.parent / "before-the-descent"))
from descent_results import historic_layouts, measure_stock, timeline, verifier

ROLES = ("release", "trial")


def fingerprint(race):
    def digest(rows):
        return sha256(
            json.dumps(rows, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest()

    turns = [
        [row["frame"], row["tool"], row["params"]]
        for row in parsed(race, "turns.jsonl")
    ]
    pictures = sorted(timeline(parsed(race, "packets.jsonl")).items())
    return {
        "controls": len(turns),
        "pictures": len(pictures),
        "program": digest(turns),
        "camera": digest(pictures),
    }


def clock(folder):
    fields = ("complete", "turns", "camera_frames", "decision_grid")
    return {
        role: {k: a[k] for k in fields}
        for role in ROLES
        for a in [read(folder / (role + "-audit.json"))]
    }


def callback_times(root, rows):
    """Compare end-to-end replies on identical requests before steering diverges."""
    samples = {role: [] for role in ROLES}
    guided = []
    for name, row in rows.items():
        if not row["complete"]:
            continue
        folder = root / ("repeat" if "repeat" in row["clocks"] else "roads") / name
        turns = [parsed(folder / (name + "-" + role), "turns.jsonl") for role in ROLES]
        first = row["comparison"]["first_different_request"]
        for a, b in zip(*turns, strict=True):
            if first is not None and a["frame"] >= first:
                break
            fields = ("frame", "image_sha256", "tool", "params")
            assert all(a[k] == b[k] for k in fields)
            samples["release"].append(a["relay_ms"])
            samples["trial"].append(b["relay_ms"])
        guided.extend(row["trial"]["relay_ms"]["paired"])

    def stats(values):
        ordered = sorted(values)
        return {
            "count": len(ordered),
            "median": median(ordered),
            "p95": ordered[ceil(0.95 * len(ordered)) - 1],
            "maximum": max(ordered),
        }

    return {
        "matched_requests": {k: stats(v) for k, v in samples.items() if v},
        "candidate_refill_replies": stats(guided) if guided else None,
    }


def run_pair(job):
    root, entrant, kit, name, seed, order = job
    sys.path[:0] = [str(entrant), str(kit)]
    import agent
    from race_score import read_race_score

    builds = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["trial"]["agent"]
    )
    labels = read(HERE / "score-labels.json")
    folder = root / "roads" / name
    attempts = {"original": clock(folder)}
    if not all(r["complete"] for r in attempts["original"].values()):
        folder = root / "repeat" / name
        attempts["repeat"] = clock(folder)
    row = {"seed": seed, "order": order, "clocks": attempts}
    if not all(r["complete"] for r in list(attempts.values())[-1].values()):
        return name, {**row, "complete": False}, []
    host = read(folder / "host.json")
    assert (host["os"], host["machine"], host["order"]) == ("Linux", "x86_64", order)
    assert (
        host["stage"]["verified_files"] == 102
        and host["stage"]["notebook"] == builds["release"]["notebook"]
    )
    used = set()
    paths = {role: folder / (name + "-" + role) for role in ROLES}
    for role, path in paths.items():
        score = inspect_race(
            folder,
            role,
            builds[role],
            labels,
            agent,
            read_race_score,
            road=name,
            seed=seed,
        )
        assert score["complete"] and (score["controls"], score["pictures"]) == (
            599,
            2396,
        )
        turns = {r["frame"]: r["relay_ms"] for r in parsed(path, "turns.jsonl")}
        delays = sorted(turns.values())
        assert len(delays) == 599 and delays[0] >= 0
        trace = scan(path, agent, exact=(role == "trial"), detail=True)
        if role == "trial":
            for event in trace["events"]:
                keys = [list(agent.PAIR_KEYS[d]) for d in event["directions"]]
                assert keys == keys_at(path, event["frame"])
        score["decisions"] = trace
        score["relay_ms"] = {
            "median": median(delays),
            "p95": delays[ceil(0.95 * len(delays)) - 1],
            "maximum": max(delays),
            "paired": [turns[e["frame"]] for e in trace["events"]],
        }
        row[role] = score
        used.update(c["score_crop"] for c, _ in cards(path))
    assert row["release"]["layout"] == row["trial"]["layout"]
    diff = steering(paths["release"], paths["trial"])
    change = row["release"]["decisions"]["different"]
    first = diff["first_different_request"]
    assert first == next(iter(change), None)
    if first is not None:
        assert diff["matched_prior_requests"] == first // 4 - 1
        assert diff["picture_at_request"][0] == diff["picture_at_request"][1]
        assert diff["matched_prior_pictures"] >= first + 4
    row.update(complete=True, comparison=diff, excursions=[])
    for event in row["trial"]["decisions"]["events"]:
        if event["continued"]:
            continue
        frame = event["frame"]
        leading, trailing = event["squares"]
        # Keep the entire bounded outbound search and its first clear view on film.
        picks = [
            {"frame": frame, "target": box, "contact_frame": frame + 26}
            for box in (trailing, leading)
        ]
        windows = {
            key: photographed(
                paths[role], *picks, event["speed"], agent, read_race_score
            )
            for key, role in (("original", "release"), ("trial", "trial"))
        }
        verified = collections(windows, "trailing")
        row["excursions"].append(
            {"frame": frame, "squares": event["squares"], "pickups": verified}
        )
    if name == "descent2":
        refs = read(HERE / "archived-target.json")
        row["archive_comparison"] = {
            role: fingerprint(paths[role]) == refs[role]["fingerprint"]
            for role in ROLES
        }
    print(
        name,
        row["release"]["best"],
        row["trial"]["best"],
        "first change",
        first,
        flush=True,
    )
    return name, row, sorted(used)


def measure(root, entrant, kit):
    schedule = read(HERE / "courses.json")
    cases = {name: seed for group in schedule.values() for name, seed in group.items()}
    jobs = [
        (
            root,
            entrant,
            kit,
            n,
            seed,
            (["trial", "release"] if i % 2 == 0 else list(ROLES)),
        )
        for i, (n, seed) in enumerate(cases.items())
    ]
    with ProcessPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(run_pair, jobs))
    rows = {name: outcome for name, outcome, _ in outcomes}
    assert {k for _, _, keys in outcomes for k in keys} == set(
        read(HERE / "score-labels.json")
    )
    layouts = historic_layouts()
    earlier = read(HERE.parent / "before-the-descent/results.json")
    for group in ("primary", "unseen"):
        layouts.update(r["release"]["layout"] for r in earlier[group]["roads"].values())
    distinct = [r["release"]["layout"] for r in rows.values() if r["complete"]]
    assert len(distinct) == len(set(distinct))
    fresh = {name: rows[name] for name in schedule["unseen"]}
    good = {n: r for n, r in fresh.items() if r["complete"]}
    assert all(r["release"]["layout"] not in layouts for r in good.values())
    totals = {
        role: {
            "best": sum(r[role]["best"] for r in good.values()),
            "crashes": sum(len(r[role]["crash_frames"]) for r in good.values()),
            "decisions": 599 * len(good),
            "pictures": 2396 * len(good),
        }
        for role in ROLES
    }
    changed = [n for n, r in good.items() if r["comparison"]["differing_requests"]]
    improved = [
        n
        for n in changed
        if good[n]["trial"]["best"] > good[n]["release"]["best"]
        or len(good[n]["trial"]["crash_frames"])
        < len(good[n]["release"]["crash_frames"])
    ]
    clean_lost = [
        n
        for n, r in good.items()
        if not r["release"]["crash_frames"] and r["trial"]["crash_frames"]
    ]
    target = rows["descent2"]
    recovered = (
        target["complete"]
        and all(target["archive_comparison"].values())
        and target["trial"]["final"] == 639
        and not target["trial"]["crash_frames"]
        and len(target["excursions"]) == 1
        and [e["frame"] for e in target["excursions"][0]["pickups"]] == [872, 876]
    )
    passed = (
        len(good) == len(fresh)
        and bool(improved)
        and not clean_lost
        and totals["trial"]["best"] >= totals["release"]["best"]
        and totals["trial"]["crashes"] <= totals["release"]["crashes"]
    )
    return {
        "earlier_distinct_layouts": len(layouts),
        "callback_ms": callback_times(root, rows),
        "target_reproduced": recovered,
        "target": target,
        "fresh": {
            "roads": fresh,
            "totals": totals,
            "changed": changed,
            "improved": improved,
            "lost_clean_finishes": clean_lost,
            "passed": passed,
        },
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for n in ("root", "kit"):
        parser.add_argument(n, type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--restore", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root, kit = args.root.resolve(), args.kit.resolve()
    player = args.candidate.resolve() if args.candidate else root / "portable/installed"
    if args.restore:
        from restore_descent import replay

        manifest = read(HERE / "archives.json")
        verifier.restore_archives(args.restore.resolve(), root, manifest)
        player = replay(args.restore.resolve(), root, kit, manifest, study=HERE)
    report = measure(root, player, kit)
    stock = measure_stock(root, HERE)
    decision = verifier.qualification(
        {
            "controls": {"passed": report["target_reproduced"]},
            "fresh": {"passed": report["fresh"]["passed"]},
        },
        stock,
        HERE,
        installed_tests=762,
    )
    for n, value in (
        ("results", report),
        ("stock", stock),
        ("qualification", decision),
    ):
        dest = HERE / (n + ".json")
        if args.check or args.restore:
            assert read(dest) == value, dest
        else:
            dest.write_text(json.dumps(value, indent=2) + "\n")
    print(report["target_reproduced"], report["fresh"]["totals"], decision, flush=True)
