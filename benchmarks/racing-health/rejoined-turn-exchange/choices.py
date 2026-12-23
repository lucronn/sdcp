"""Reconstruct each parent's photographed reply and actual applied keys on a shared roadway."""

import argparse
from pathlib import Path
import sys
from runner import HERE, HEALTH, IDS, PARENTS, SUITE, read, save

sys.path.insert(0, str(HEALTH / "clear-the-whole-turn"))
from playfield_rejoin import road_digest, parsed, keys_at


def original(root, role, road):
    study = PARENTS[role]
    repeated = (
        read(study / "repeats.json").get("primary", [])
        if (study / "repeats.json").exists()
        else []
    )
    return root / ("primary-repeat" if road in repeated else "primary") / road


def measure(roots):
    result = {}
    for n, road in SUITE["roads"].items():
        target = result[n] = {}
        for frame in road["frames"]:
            choices = {}
            for role, r in roots.items():
                folder = original(r, role, n)
                run = folder / (n + "-trial")
                receipt = read(run / "practice.json")
                assert (
                    receipt["notebook_sha256"] == IDS[role]["notebook"]
                    and receipt["source_sha256"] == IDS[role]["agent"]
                )
                assert receipt["practice_racing_layout"]["seed"] == road["seed"]
                audit = read(folder / "trial-audit.json")
                assert (
                    audit["complete"]
                    and audit["matched"] == 599
                    and audit["camera_frames"] == 2396
                )
                (turn,) = [x for x in parsed(run, "turns.jsonl") if x["frame"] == frame]
                picture = turn["image_sha256"]
                applied = keys_at(run, frame)
                assert applied and len(applied) == 4
                choices[role] = dict(
                    picture=picture,
                    road=road_digest(run, picture),
                    action=[turn["tool"], turn["params"]],
                    applied=applied,
                    layout=audit["layout"],
                )
            left, right = choices.values()
            assert left["road"] == right["road"] and left["layout"] == right["layout"]
            assert left["applied"] != right["applied"]
            choices["first_possible_effect"] = (
                frame
                + 5
                + next(
                    i
                    for i, (a, b) in enumerate(
                        zip(left["applied"], right["applied"], strict=True)
                    )
                    if a != b
                )
            )
            target[str(frame)] = choices
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stripe", type=Path)
    p.add_argument("edge", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    result = measure(dict(release=a.stripe.resolve(), trial=a.edge.resolve()))
    if a.check:
        assert result == read(HERE / "choices.json")
    else:
        save(HERE / "choices.json", result)
    print({n: list(events) for n, events in result.items()})
