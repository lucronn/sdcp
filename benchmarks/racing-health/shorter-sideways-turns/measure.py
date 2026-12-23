"""Verify native steering against each camera and score both shorter replies."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys
from experiment import CASES, HERE, PARENT, PREVIOUS, ROADS, course, read
from registered_camera import clear_gauge, window
from score import cards, inspect_race, keys_at, parsed, steering
from pair import inspect


def attempts(root):
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").is_file() else []
    for case in CASES:
        for group in ("first", "repeat") if case in repeats else ("first",):
            yield group, case, root / group / case


def own_replies(race):
    decisions = inspect(race, "player", replay_only=True)["choices"]
    rows = parsed(race, "turns.jsonl")
    changed = []
    for d, t in zip(decisions, rows, strict=True):
        assert (d["frame"], d["image"]) == (t["frame"], t["image_sha256"])
        if d["choice"] != [t["tool"], t["params"]]:
            changed.append(
                {"frame": d["frame"], "image": d["image"], "ordinary": d["choice"]}
            )
    return changed


def measure(root, historical, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent
    from race_score import read_race_score

    builds = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["control-held2"]["agent"]
    )
    refs = read(PREVIOUS / "results.json")["roads"]
    choices = read(HERE / "choices.json")
    labels = read(HERE / "labels.json")
    rows, selected, paths, used = {}, {}, {}, set()
    for group, case, folder in attempts(root):
        road, seed = course(case)
        host = read(folder / "host.json")
        assert (
            host["os"],
            host["machine"],
            host["case"],
            host["stage"]["verified_files"],
        ) == ("Linux", "x86_64", case, 102)
        assert host["stage"]["notebook"] == read(PARENT / "release.json")["notebook"]
        assert read(folder / "builds.json") == {"player": builds[case]}
        key = group + "/" + case
        if group == "repeat":
            assert not rows["first/" + case]["complete"]
        row = inspect_race(
            folder,
            "player",
            builds[case],
            labels,
            agent,
            read_race_score,
            road=road,
            seed=seed,
        )
        race = folder / (road + "-player")
        rows[key], paths[key], selected[case] = row, race, key
        used.update(c["score_crop"] for c, _ in cards(race))
    assert used == set(labels)
    roads = {}
    for road in ROADS:
        prior = refs[road]
        original = historical / prior["selected"] / road
        historical_old, historical_three = [
            original / (road + "-" + r) for r in ("release", "trial")
        ]
        baseline = selected["control-" + road]
        old = paths[baseline]
        history = steering(historical_old, old)
        control = rows[baseline]
        prior_pair = prior["attempts"][prior["selected"]]
        repeated = (
            control == prior_pair["release"]
            and history["differing_requests"] == history["differing_pictures"] == 0
        )
        choices_here = {}
        for role in ("one", "two"):
            case = role + "-" + road
            key = selected[case]
            row, race = rows[key], paths[key]
            choice = choices[case]
            frame = choice["frame"]
            changes = own_replies(race)
            accepted = keys_at(race, frame)
            registered = [t for t in parsed(race, "turns.jsonl") if t["frame"] == frame]
            comparison = steering(old, race)
            valid = (
                control["complete"]
                and repeated
                and row["complete"]
                and control["layout"] == row["layout"]
                and changes
                == [
                    {
                        "frame": frame,
                        "image": choice["image"],
                        "ordinary": choice["initial"],
                    }
                ]
                and len(registered) == 1
                and [registered[0]["tool"], registered[0]["params"]]
                == choice["replacement"]
                and accepted == choice["replacement_keys"]
                and keys_at(old, frame) == choice["original_keys"]
                and comparison["first_different_request"] == frame
                and comparison["matched_prior_requests"] == frame // 4 - 1
                and comparison["matched_prior_pictures"] >= choice["effect"] - 1
            )
            item = {
                "verified": valid,
                "best": row["best"],
                "crashes": len(row["cards"]),
                "accepted": accepted,
                "own_camera": changes,
                "comparison": comparison,
            }
            if valid:
                windows = {
                    name: window(
                        path, choice, agent, read_race_score, last_frame=frame + 40
                    )
                    for name, path in (
                        ("control", old),
                        ("three", historical_three),
                        ("shorter", race),
                    )
                }
                item["first_clear_gauge"] = clear_gauge(windows, choice["effect"])
                item["at_two_seconds"] = {
                    name: w[str(frame + 40)] for name, w in windows.items()
                }
                item["improved_over_three"] = (
                    row["best"] > prior_pair["trial"]["best"] and not row["cards"]
                )
            choices_here[role] = item
        roads[road] = {
            "seed": prior["seed"],
            "original": control["best"],
            "three": prior_pair["trial"]["best"],
            "control_reproduced": repeated,
            "choices": choices_here,
        }
    verified = all(v["verified"] for r in roads.values() for v in r["choices"].values())
    qualified = verified and any(
        v["improved_over_three"] for r in roads.values() for v in r["choices"].values()
    )
    totals = {
        role: {
            "best": sum(r["choices"][role]["best"] for r in roads.values()),
            "crashes": sum(r["choices"][role]["crashes"] for r in roads.values()),
        }
        for role in ("one", "two")
    }
    winner = (
        max(
            ("one", "two"),
            key=lambda role: (
                totals[role]["best"],
                -totals[role]["crashes"],
                role == "one",
            ),
        )
        if qualified
        else None
    )
    return {
        "attempts": rows,
        "selected": selected,
        "roads": roads,
        "complete": verified,
        "totals": totals,
        "portable_cap": winner,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("root", "historical", "player", "kit"):
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = measure(
        *(getattr(a, n).resolve() for n in ("root", "historical", "player", "kit"))
    )
    dest = HERE / "results.json"
    if a.check:
        assert data == read(dest)
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    print(data["complete"], data["totals"], data["portable_cap"])
