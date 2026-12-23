"""Measure the live outcomes, check the first changed controls and compare the registered road groups."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys
from statistics import median
from math import ceil

from exposure import HERE, read, scan

sys.path.insert(0, str(HERE.parent / "right-turn-clearance"))
from score import cards, inspect_race, keys_at, parsed, steering

sys.path.insert(0, str(HERE.parent / "confirm-the-crash"))
from measure import earlier_layouts, verifier, PREVIOUS
from stock import measure as measure_stock

sys.path.insert(0, str(HERE.parent / "sideways-before-crash"))
from timing import pictured_window
from probe_results import timeline
from PIL import Image


def historic_layouts():
    layouts = earlier_layouts()
    for study in (
        PREVIOUS,
        HERE.parent / "confirm-the-crash",
        HERE.parent / "cap-stripe-time",
        HERE.parent / "narrow-edge-width",
    ):
        report = read(study / "results.json")
        for group in ("controls", "fresh"):
            layouts.update(
                row["release"]["layout"] for row in report[group]["roads"].values()
            )
    return layouts


def pair(root, course, seed, order, labels, builds, agent, reader):
    original = root / "roads" / course
    original_audits = {role: read(original / (role + "-audit.json")) for role in builds}
    complete = all(a["complete"] for a in original_audits.values())
    folder = original if complete else root / "repeat" / course
    host = read(folder / "host.json")
    assert (host["os"], host["machine"]) == ("Linux", "x86_64")
    assert host["order"] == order and host["stage"]["verified_files"] == 102
    assert host["stage"]["notebook"] == builds["release"]["notebook"]
    locations = {role: folder / (course + "-" + role) for role in builds}
    measurements = {
        role: inspect_race(
            folder, role, identity, labels, agent, reader, road=course, seed=seed
        )
        for role, identity in builds.items()
    }
    for role, row in measurements.items():
        assert row["complete"] and (row["controls"], row["pictures"]) == (599, 2396)
        delays = sorted(t["relay_ms"] for t in parsed(locations[role], "turns.jsonl"))
        assert len(delays) == 599 and delays[0] >= 0
        row["relay_ms"] = dict(
            median=median(delays), p95=delays[ceil(0.95 * len(delays)) - 1]
        )
    assert measurements["release"]["layout"] == measurements["trial"]["layout"]
    photos = steering(locations["release"], locations["trial"])
    traces = {
        role: scan(race, parent_packets=(role == "release"))
        for role, race in locations.items()
    }
    difference = photos["first_different_request"]
    for role, trace in traces.items():
        first = next(iter(trace["events"]), None)
        assert (first["frame"] if first else None) == difference
        if not first:
            assert photos["differing_pictures"] == photos["differing_requests"] == 0
        else:
            assert (
                first["image"]
                == photos["picture_at_request"][0]
                == photos["picture_at_request"][1]
            )
            assert photos["matched_prior_requests"] == difference // 4 - 1
            assert photos["matched_prior_pictures"] >= difference + 4
            keys = keys_at(locations[role], difference)
            side = "ArrowRight" if first["side"] == "right" else "ArrowLeft"
            expected = (
                [["ArrowDown"]] * 4
                if role == "release"
                else [[side]] + [["ArrowDown"]] * 3
            )
            assert keys == expected
            trace["first_accepted_keys"] = keys
    used = {c["score_crop"] for race in locations.values() for c, _ in cards(race)}
    row = dict(
        seed=seed, order=order, **measurements, comparison=photos, decisions=traces
    )
    if (
        not measurements["release"]["crash_frames"]
        and not measurements["trial"]["crash_frames"]
    ):
        # The known positive-exposure controls may choose different keys and rejoin.
        # Compare the visible score area even when the rest of the picture differs.
        left, right = (
            timeline(parsed(race, "packets.jsonl")) for race in locations.values()
        )
        assert left.keys() == right.keys() and len(left) == 2396
        changed_hud = []
        for frame in left:
            if left[frame] != right[frame]:
                crops = []
                for role, key in (("release", left[frame]), ("trial", right[frame])):
                    with Image.open(
                        locations[role] / "pictures" / (key + ".jpg")
                    ) as shot:
                        crops.append(
                            shot.convert("RGB").crop((64, 64, 192, 128)).tobytes()
                        )
                if crops[0] != crops[1]:
                    changed_hud.append(frame)
        row["clean_score_area"] = dict(measured=len(left), different_frames=changed_hud)
    if not complete:
        row["original_clock"] = {
            k: {
                f: a[f] for f in ("complete", "turns", "camera_frames", "decision_grid")
            }
            for k, a in original_audits.items()
        }
    return row, used


def measure(root):
    import agent
    from race_score import read_race_score

    builds = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["trial"]["agent"]
    )
    known = historic_layouts()
    seen = set()
    used = set()
    labels = read(HERE / "score-labels.json")
    histories = read(HERE / "earlier-roads.json")
    schedule = read(HERE / "courses.json")
    result = dict(earlier_distinct_layouts=len(known))
    for group, courses in schedule.items():
        races = {}
        for name, seed in courses.items():
            order = ["trial", "release"] if len(seen) % 2 == 0 else ["release", "trial"]
            row, crops = pair(
                root, name, seed, order, labels, builds, agent, read_race_score
            )
            layout = row["release"]["layout"]
            assert layout not in seen and (group == "primary" or layout not in known)
            seen.add(layout)
            used.update(crops)
            if group == "primary":
                assert (
                    row["decisions"]["release"]["events"] == histories[name]["events"]
                )
            races[name] = row
        totals = {
            role: {
                metric: sum(
                    r[role][metric]
                    if metric != "crashes"
                    else len(r[role]["crash_frames"])
                    for r in races.values()
                )
                for metric in ("best", "crashes", "controls", "pictures")
            }
            for role in builds
        }
        changed = [
            name
            for name, r in races.items()
            if r["comparison"]["first_different_request"] is not None
        ]
        improved = [
            name
            for name in changed
            if races[name]["trial"]["best"] > races[name]["release"]["best"]
            or len(races[name]["trial"]["crash_frames"])
            < len(races[name]["release"]["crash_frames"])
        ]
        clean = [name for name, r in races.items() if not r["release"]["crash_frames"]]
        checks = dict(
            total_points_held=totals["trial"]["best"] >= totals["release"]["best"],
            no_extra_crashes=totals["trial"]["crashes"] <= totals["release"]["crashes"],
            improved_changed_road=bool(improved),
            clean_roads_unchanged=not set(clean).intersection(changed),
        )
        result[group] = dict(
            roads=races,
            totals=totals,
            changed=changed,
            improved=improved,
            checks=checks,
        )
    assert used == set(labels)
    target = result["primary"]["roads"]["width06"]
    old, new = target["release"], target["trial"]
    assert (
        old["crash_frames"] == [758, 1517]
        and old["cards"] == [209, 208]
        and target["comparison"]["first_different_request"] == 748
    )
    frame = new["crash_frames"][0] if new["crash_frames"] else 2400
    score = new["cards"][0] if new["cards"] else new["final"]
    assert score is not None
    result["target_life"] = dict(
        original_end=758,
        original_points=209,
        trial_end=frame,
        trial_points=score,
        finished_clock=not new["crash_frames"],
        recovered=frame > 758 and score > 209,
    )
    group = "repeat" if "original_clock" in target else "roads"
    result["target_cameras"] = {
        role: pictured_window(
            root / group / "width06" / ("width06-" + role),
            744,
            764,
            agent,
            read_race_score,
        )
        for role in builds
    }
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("root", "kit"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--restore", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    kit = args.kit.resolve()
    if args.restore:
        from restore_descent import replay

        manifest = read(HERE / "archives.json")
        verifier.restore_archives(args.restore.resolve(), root, manifest)
        candidate = replay(args.restore.resolve(), root, kit, manifest)
    else:
        candidate = (
            args.candidate.resolve() if args.candidate else root / "portable/installed"
        )
    sys.path[:0] = [str(candidate), str(kit)]
    result = measure(root)
    compatibility = measure_stock(root, HERE)
    controls = result["primary"]
    fresh = result["unseen"]
    # The first group deliberately consists of roads where the new rule steered.
    # Keep exact camera and control equality as a separate fresh-road check.
    familiar_pass = result["target_life"]["recovered"] and all(
        row["trial"]["best"] >= row["release"]["best"]
        and len(row["trial"]["crash_frames"]) <= len(row["release"]["crash_frames"])
        and (
            row["release"]["crash_frames"]
            or not row["clean_score_area"]["different_frames"]
        )
        for row in controls["roads"].values()
    )
    qualification = verifier.qualification(
        {
            "controls": {"passed": familiar_pass},
            "fresh": {"passed": all(fresh["checks"].values())},
        },
        compatibility,
        HERE,
        installed_tests=756,
    )
    for key, data in (
        ("results", result),
        ("stock", compatibility),
        ("qualification", qualification),
    ):
        path = HERE / (key + ".json")
        if args.restore or args.check:
            assert data == read(path)
        else:
            path.write_text(json.dumps(data, indent=2) + "\n")
    print(result["target_life"])
    for key in ("primary", "unseen"):
        print(key, result[key]["totals"], result[key]["changed"], result[key]["checks"])
