"""Measure native steering, the first unobstructed gauge and the photographed race outcomes."""

import json
import subprocess
import sys
from argparse import ArgumentParser
from hashlib import sha256
from math import ceil
from pathlib import Path
from statistics import median

from experiment import CASES, HERE, PINS, PRIOR, course, read
from registered_camera import clear_gauge, life_end, window
from score import cards, inspect_race, keys_at, parsed, steering


def attempts(root):
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").exists() else []
    for case in CASES:
        yield "first", case, root / "first" / case
        if case in repeats:
            yield "repeat", case, root / "repeat" / case


def previous(root, case):
    if case == "selected-clean":
        return root / "previous" / "descent1" / "descent1-trial"
    role = "control" if case == "selected-target" else case.replace("left-", "escape-")
    return root / "previous" / role / "pair14-player"


def report(root, kit):
    builds = read(HERE / "builds.json")
    labels = read(HERE / "labels.json")
    source = root / "pins/selected-target/player"
    sys.path[:0] = [str(source), str(kit)]
    import agent
    from race_score import read_race_score

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["selected-target"]["agent"]
    )
    selected = {}
    rows = {}
    paths = {}
    for group, case, folder in attempts(root):
        road, seed = course(case)
        host = read(folder / "host.json")
        assert (
            host["case"],
            host["os"],
            host["machine"],
            host["stage"]["verified_files"],
        ) == (case, "Linux", "x86_64", 102)
        assert host["stage"]["notebook"] == read(PINS / "release.json")["notebook"]
        assert read(folder / "builds.json") == {"player": builds[case]}
        race = folder / (road + "-player")
        value = inspect_race(
            folder,
            "player",
            builds[case],
            labels,
            agent,
            read_race_score,
            road=road,
            seed=seed,
        )
        turns = parsed(race, "turns.jsonl")
        times = sorted(t["relay_ms"] for t in turns)
        value["relay_ms"] = {
            "median": median(times),
            "p95": times[ceil(0.95 * len(times)) - 1],
            "max": max(times),
        }
        key = group + "/" + case
        rows[key] = value
        paths[key] = race
        selected[case] = key
    used = {c["score_crop"] for race in paths.values() for c, _ in cards(race)}
    assert used == set(labels)

    def selected_path(case):
        return paths[selected[case]]

    def selected_row(case):
        return rows[selected[case]]

    baselines = {}
    for case in ("selected-target", "selected-clean", "left-first", "left-fifth"):
        historical = previous(root, case)
        prior = read(historical / "practice.json")
        assert prior["notebook_sha256"] == builds[case]["notebook"]
        record = selected_row(case)
        same = steering(historical, selected_path(case))
        record["historical_replay"] = same
        baselines[case] = (
            record["complete"]
            and same["matched_prior_requests"] == 599
            and same["matched_prior_pictures"] == 2396
        )

    def own_camera(case, normal):
        return json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    HERE / "compare.py",
                    normal,
                    selected_path(case),
                    root / "pins" / normal / "player",
                    kit,
                ]
            )
        )["changes"]

    probes = {}
    targets = read(PRIOR / "life-openings.json")["next_decision_after_left"]
    for life, ix in (("first", 0), ("fifth", 4)):
        left, up = "left-" + life, "up-" + life
        r1, r2 = selected_path(left), selected_path(up)
        row1, row2 = selected_row(left), selected_row(up)
        target = targets[life]
        frame = target["frame"]
        effect = frame + 5
        same = steering(r1, r2)
        diffs = own_camera(up, left)
        accepted = keys_at(r2, frame)
        prefix = (
            rows[selected[left]]["cards"][:ix] == row2["cards"][:ix]
            and row1["crash_frames"][:ix] == row2["crash_frames"][:ix]
        )
        eligible = (
            baselines[left]
            and row2["complete"]
            and same["first_different_request"] == frame
            and same["matched_prior_requests"] == frame // 4 - 1
            and same["matched_prior_pictures"] >= effect - 1
            and [c["frame"] for c in diffs] == [frame]
            and diffs[0]["image"] == target["image"]
            and keys_at(r1, frame) == [["ArrowRight"]] * 4
            and accepted == [["ArrowUp"]] * 4
            and prefix
        )
        result = {
            "eligible": eligible,
            "comparison": same,
            "own_camera": diffs,
            "accepted": accepted,
            "first_possible_picture": effect,
        }
        if eligible:
            probe = {"frame": frame, "effect": effect}
            windows = {
                name: window(race, probe, agent, read_race_score)
                for name, race in (("left", r1), ("up", r2))
            }
            one, two = life_end(row1, ix), life_end(row2, ix)
            result.update(
                windows=windows,
                gauge=clear_gauge(windows, effect),
                left=one,
                up=two,
                recovery=two["frame"] > one["frame"] and two["score"] > one["score"],
            )
        probes[life] = result
    cameras = {}
    for road in ("target", "clean"):
        standard, candidate = "selected-" + road, "camera-" + road
        baseline, trial = selected_path(standard), selected_path(candidate)
        same = steering(baseline, trial)
        diffs = own_camera(candidate, standard)
        turns = {t["frame"]: t for t in parsed(trial, "turns.jsonl")}
        events = []
        for old in diffs:
            f = old["frame"]
            t = turns[f]
            events.append(
                {
                    "frame": f,
                    "image": old["image"],
                    "ordinary": old["choice"],
                    "actual": [t["tool"], t["params"]],
                    "accepted": keys_at(trial, f),
                    "relay_ms": t["relay_ms"],
                }
            )
        first = read(HERE / "camera-replay.json")[road]["changes"][0]
        valid = bool(
            events
            and events[0]["frame"] == first["frame"] == same["first_different_request"]
            and events[0]["image"] == first["image"]
            and events[0]["actual"] == first["choice"]
            and same["matched_prior_requests"] == first["frame"] // 4 - 1
            and same["matched_prior_pictures"] >= first["frame"] + 5
            and all(event["accepted"] is not None for event in events)
        )
        cameras[road] = {
            "eligible": baselines[standard]
            and selected_row(candidate)["complete"]
            and valid,
            "comparison": same,
            "interventions": events,
        }
        if cameras[road]["eligible"]:
            at = first["frame"]
            target = {"frame": at, "effect": at + 6}
            windows = {
                name: window(path, target, agent, read_race_score)
                for name, path in (("selected", baseline), ("camera", trial))
            }
            cameras[road].update(windows=windows, gauge=clear_gauge(windows, at + 8))
    return {
        "attempts": rows,
        "selected": selected,
        "baselines": baselines,
        "probes": probes,
        "camera": cameras,
        "complete": all(baselines.values())
        and all(v["eligible"] for v in [*probes.values(), *cameras.values()]),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("recordings", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("--check", action="store_true")
    a = cli.parse_args()
    data = report(a.recordings.resolve(), a.kit.resolve())
    dest = HERE / "results.json"
    if a.check:
        assert read(dest) == data
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    print("Comparable", data["complete"], "controls", data["baselines"])
    for name, key in data["selected"].items():
        row = data["attempts"][key]
        print(name, row["cards"], row["final"], row["best"])
    for life, row in data["probes"].items():
        print(life, row.get("left"), row.get("up"), row.get("gauge"))
