"""Compare both native controls against their originals and both variants on their own pictures."""

import json
import subprocess
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from experiment import CASES, HERE, PARENT, PRIOR, TARGETS, course, read
from registered_camera import clear_gauge, life_end, window
from score import cards, inspect_race, keys_at, parsed, steering


def attempts(root):
    path = HERE / "repeats.json"
    repeats = read(path) if path.exists() else []
    for case in CASES:
        yield "first", case, root / "first" / case
        if case in repeats:
            yield "repeat", case, root / "repeat" / case


def later_gauges(windows, start, end):
    counts = {"turn_higher": 0, "equal": 0, "turn_lower": 0}
    clear = {}
    for f in range(start, end):
        a, b = (windows[k].get(str(f), {}) for k in ("selected", "turn"))
        if a.get("clear") and b.get("clear"):
            difference = b["filled_rows"] - a["filled_rows"]
            label = (
                "turn_higher"
                if difference > 0
                else "turn_lower"
                if difference < 0
                else "equal"
            )
            counts[label] += 1
            clear[f] = (label, a["filled_rows"], b["filled_rows"])
    first = None
    for f, (label, _, _) in clear.items():
        if label != "equal" and all(
            clear.get(t, (None,))[0] == label for t in (f + 1, f + 2)
        ):
            first = {
                "frame": f,
                "gauges": [list(clear[t][1:]) for t in range(f, f + 3)],
            }
            break
    return {"clear_frame_counts": counts, "first_three_different": first}


def report(root, kit):
    ids = read(HERE / "builds.json")
    labels = read(HERE / "labels.json")
    choices = read(HERE / "choices.json")
    player = root / "pins/selected-held6/player"
    sys.path[:0] = [str(player), str(kit)]
    import agent
    from race_score import read_race_score

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == ids["selected-held6"]["agent"]
    )
    rows = {}
    selected = {}
    paths = {}
    used = set()
    for group, case, folder in attempts(root):
        road, seed = course(case)
        host = read(folder / "host.json")
        assert (
            host["case"],
            host["os"],
            host["machine"],
            host["stage"]["verified_files"],
        ) == (case, "Linux", "x86_64", 102)
        assert host["stage"]["notebook"] == read(PARENT / "release.json")["notebook"]
        assert read(folder / "builds.json") == {"player": ids[case]}
        key = group + "/" + case
        rows[key] = inspect_race(
            folder,
            "player",
            ids[case],
            labels,
            agent,
            read_race_score,
            road=road,
            seed=seed,
        )
        paths[key] = folder / (road + "-player")
        used.update(c["score_crop"] for c, _ in cards(paths[key]))
        selected[case] = key
    assert used == set(labels)
    roads = {}
    for road, target in TARGETS.items():
        base, trial = "selected-" + road, "turn-" + road
        control, variant = [rows[selected[k]] for k in (base, trial)]
        old, new = [paths[selected[k]] for k in (base, trial)]
        original = root / "original" / base / (road + "-player")
        ref = read(PRIOR / "fresh.json")["roads"][road]
        previous = ref["attempts"][ref["selected"]["selected"]]
        assert (
            ids[base]["notebook"] == read(original / "practice.json")["notebook_sha256"]
        )
        replay = steering(original, old)
        choice = choices[trial]
        frame = choice["frame"]
        common = steering(old, new)
        on_camera = json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    PRIOR / "compare.py",
                    "selected-target",
                    new,
                    player,
                    kit,
                ]
            )
        )
        accepted = keys_at(new, frame)
        registration = [r for r in parsed(new, "turns.jsonl") if r["frame"] == frame]
        control_ok = (
            control == previous
            and control["complete"]
            and replay["matched_prior_requests"] == 599
            and replay["matched_prior_pictures"] == 2396
        )
        changed_ok = (
            variant["complete"]
            and on_camera["turns"] == 599
            and on_camera["changes"]
            == [{"frame": frame, "image": choice["image"], "choice": choice["initial"]}]
            and len(registration) == 1
            and [registration[0]["tool"], registration[0]["params"]]
            == choice["replacement"]
            and accepted == choice["replacement_keys"]
            and keys_at(old, frame) == choice["original_keys"]
            and control["layout"] == variant["layout"]
            and common["first_different_request"] == frame
            and common["matched_prior_requests"] == frame // 4 - 1
            and common["matched_prior_pictures"] >= choice["effect"] - 1
        )
        item = {
            "seed": target["seed"],
            "eligible": control_ok and changed_ok,
            "control_reproduced": control_ok,
            "historical": replay,
            "comparison": common,
            "own_camera": on_camera,
            "accepted": accepted,
        }
        if item["eligible"]:
            one, two = life_end(control, 0), life_end(variant, 0)
            assert (
                one["frame"] == target["crash_frame"]
                and one["score"] == target["first_life_points"]
            )
            first_blocked = (
                frame
                + target["decision"]["routes"]["after_selected"]["clear_ticks"]
                + 1
            )
            windows = {
                k: window(
                    p,
                    choice,
                    agent,
                    read_race_score,
                    last_frame=min(one["frame"], two["frame"]),
                )
                for k, p in (("selected", old), ("turn", new))
            }
            item.update(
                selected_life=one,
                changed_life=two,
                first_possible_picture=choice["effect"],
                projected_contact_frame=first_blocked,
                windows=windows,
                gauge=clear_gauge(windows, first_blocked),
                later_gauges=later_gauges(
                    windows, first_blocked, min(one["frame"], two["frame"])
                ),
                recovery=two["frame"] > one["frame"] and two["score"] > one["score"],
            )
        roads[road] = item
    return {
        "attempts": rows,
        "selected": selected,
        "roads": roads,
        "complete": all(r["eligible"] for r in roads.values()),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("recordings", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("--check", action="store_true")
    a = cli.parse_args()
    result = report(a.recordings.resolve(), a.kit.resolve())
    dest = HERE / "results.json"
    if a.check:
        assert result == read(dest)
    else:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    for road, item in result["roads"].items():
        print(
            road,
            *(
                item.get(k)
                for k in (
                    "eligible",
                    "selected_life",
                    "changed_life",
                    "gauge",
                    "recovery",
                )
            ),
        )
