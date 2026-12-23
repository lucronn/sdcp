"""Score the frozen portable driver, verify the two recovered paths and preserve every native attempt."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from freeze import HEALTH, HERE, inspect, read, unpack_archive

sys.path.insert(0, str(HEALTH / "paired-refill-route"))
from pair_results import fingerprint
from score import cards, inspect_race, keys_at, parsed, steering
from registered_camera import clear_gauge, window

ROLES = ("release", "trial")
EARLIER = HEALTH / "hold-the-racing-escape"
RECENT = HEALTH / "two-fresh-road-turns"


def references(earlier_assets, recent_assets, scratch):
    out = {}
    for study, assets, manifest, group, role in (
        (EARLIER, earlier_assets, "fresh-archives.json", "fresh", "selected"),
        (RECENT, recent_assets, "archives.json", "first", "turn"),
    ):
        entries = read(study / manifest)[group]
        for case, entry in entries.items():
            if not case.startswith(role + "-"):
                continue
            road = case.split("-")[1]
            with TemporaryDirectory(dir=scratch) as tmp:
                folder = Path(tmp) / case
                unpack_archive(entry, assets / entry["asset"], folder)
                out[case] = fingerprint(folder / (road + "-player"))
    return out


def chosen_turns(race, agent):
    events = []
    original = agent.sideways_before_up

    def traced(directions, scroll, obs, player, line, edges):
        actual = original(directions, scroll, obs, player, line, edges)
        if list(actual) != list(directions):
            events.append(
                {
                    "frame": obs.frame,
                    "image": sha256(obs.image).hexdigest(),
                    "car": list(player),
                    "scroll": scroll.escape_scroll_speed,
                    "ordinary": list(directions),
                    "trial": list(actual),
                }
            )
        return actual

    with patch.object(agent, "sideways_before_up", traced):
        played = inspect(race, "trial", replay_only=True)
    assert played["matches"] == 599 == len(played["choices"])
    turns = {r["frame"]: r for r in parsed(race, "turns.jsonl")}
    for e in events:
        accepted = keys_at(race, e["frame"])
        assert accepted == [agent.RACE_KEYS[i] for i in e["trial"]]
        assert turns[e["frame"]]["image_sha256"] == e["image"]
        e["relay_ms"] = turns[e["frame"]]["relay_ms"]
    return events


def measure(root, trial, kit, *, single_road=None, study=HERE):
    sys.path[:0] = [str(trial), str(kit)]
    import agent
    from race_score import read_race_score

    ids = read(study / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest() == ids["trial"]["agent"]
    )
    labels = read(study / "score-labels.json")
    refs = read(study / "references.json")
    schedule = read(study / "courses.json")
    names = {**schedule["primary"], **schedule["unseen"]}
    frozen = read(study / "frozen.json")
    expected_file = study / "expected-paths.json"
    predicted = read(expected_file) if expected_file.exists() else {}
    repeats = read(study / "repeats.json") if (study / "repeats.json").exists() else []
    rows = {}
    used = set()
    for i, (name, seed) in enumerate(names.items()):
        if single_road is not None and name != single_road:
            continue
        groups = ["roads", "repeat"] if name in repeats else ["roads"]
        attempts = {}
        for group in groups:
            folder = root / group / name
            host = read(folder / "host.json")
            order = ["trial", "release"] if i % 2 == 0 else list(ROLES)
            assert (host["os"], host["machine"], host["order"]) == (
                "Linux",
                "x86_64",
                order,
            )
            assert (
                host["stage"]["verified_files"] == 102
                and host["stage"]["notebook"] == ids["release"]["notebook"]
            )
            pair = {}
            for role in ROLES:
                race = folder / (name + "-" + role)
                pair[role] = inspect_race(
                    folder,
                    role,
                    ids[role],
                    labels,
                    agent,
                    read_race_score,
                    road=name,
                    seed=seed,
                )
                used.update(card["score_crop"] for card, _ in cards(race))
            assert pair["release"]["layout"] == pair["trial"]["layout"]
            attempts[group] = pair
        if name in repeats:
            assert not all(attempts["roads"][r]["complete"] for r in ROLES)
        old, new = [folder / (name + "-" + r) for r in ROLES]
        complete = all(pair[r]["complete"] for r in ROLES)
        item = {
            "seed": seed,
            "selected": groups[-1],
            "complete": complete,
            "attempts": attempts,
        }
        if complete:
            comparison = item["comparison"] = steering(old, new)
            first_request = comparison["first_different_request"]
            first_picture = comparison["first_different_picture"]
            camera_changed_first = (
                name in predicted
                and first_picture is not None
                and (first_request is None or first_picture <= first_request)
            )
            events = chosen_turns(new, agent)
            item["events"] = events
            if events:
                tick = events[0]["frame"]
                target = {"frame": tick}
                windows = {
                    role: window(
                        race, target, agent, read_race_score, last_frame=tick + 40
                    )
                    for role, race in zip(ROLES, (old, new), strict=True)
                }
                assert windows["trial"][str(tick)]["image"] == events[0]["image"]
                if not camera_changed_first:
                    assert windows["release"][str(tick)]["image"] == events[0]["image"]
                item["first_turn_pictures"] = {
                    "first_unobstructed_gauges": clear_gauge(windows, tick + 5),
                    "samples": {
                        role: {
                            str(f): w[str(f)]
                            for f in (tick, tick + 20, tick + 40)
                            if str(f) in w
                        }
                        for role, w in windows.items()
                    },
                }
            ref = refs.get("selected-" + name)
            if ref:
                item["original_reproduced"] = fingerprint(old) == ref
                assert item["original_reproduced"]
                expected = frozen[name]["original"]["changes"]
                registered_turn = expected[0]["frame"] if expected else None
                actual_turn = events[0]["frame"] if events else None
                if camera_changed_first:
                    item["unmatched_start"] = {
                        "first_different_picture": first_picture,
                        "first_different_reply": first_request,
                        "registered_turn": registered_turn,
                        "actual_turn": actual_turn,
                    }
                else:
                    assert registered_turn == first_request == actual_turn
                    if events:
                        assert events[0]["image"] == expected[0]["image"]
            if "turn-" + name in refs:
                item["registered_reproduced"] = fingerprint(new) == refs["turn-" + name]
            if predicted.get(name, {}).get("fingerprint"):
                expected_path = predicted[name]
                actual = fingerprint(new)
                item["predicted_path"] = {
                    "actual": actual,
                    "program_matched": actual["program"]
                    == expected_path["fingerprint"]["program"],
                    "pictures_matched": actual["camera"]
                    == expected_path["fingerprint"]["camera"],
                    "score_matched": pair["trial"]["best"]
                    == expected_path["expected_best"],
                    "crashes_matched": len(pair["trial"]["cards"])
                    == expected_path["expected_crashes"],
                }
        rows[name] = item
    if single_road is not None:
        return rows[single_road], used
    assert used == set(labels)
    return summarize(rows, schedule, refs)


def summarize(rows, schedule, refs):
    complete = all(r["complete"] for r in rows.values())
    good = [(n, r["attempts"][r["selected"]]) for n, r in rows.items() if r["complete"]]
    clean_losses = [
        n
        for n, p in good
        if not p["release"]["cards"]
        and (p["trial"]["cards"] or p["trial"]["best"] < p["release"]["best"])
    ]
    targets = [n for n in schedule["primary"] if "turn-" + n in refs]
    familiar_pass = (
        all(rows[n]["complete"] for n in schedule["primary"])
        and all(rows[n].get("registered_reproduced") for n in targets)
        and not any("unmatched_start" in rows[n] for n in schedule["primary"])
        and not set(clean_losses).intersection(schedule["primary"])
    )
    totals = {
        r: {
            "best": sum(p[r]["best"] for _, p in good),
            "crashes": sum(len(p[r]["cards"]) for _, p in good),
        }
        for r in ROLES
    }
    return {
        "roads": rows,
        "complete": complete,
        "totals_on_complete_pairs": totals,
        "clean_regressions": clean_losses,
        "familiar_qualification": familiar_pass,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("trial", type=Path)
    p.add_argument("kit", type=Path)
    p.add_argument("--references", nargs=2, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    root = a.root.resolve()
    if a.references:
        data = references(*(x.resolve() for x in a.references), root)
        dest = HERE / "references.json"
    else:
        data = measure(root, a.trial.resolve(), a.kit.resolve())
        dest = HERE / "results.json"
    if a.check:
        assert data == read(dest)
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    print(
        {k: v for k, v in data.items() if k != "roads"}
        if not a.references
        else sorted(data)
    )
