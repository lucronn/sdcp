"""Replay identical observations with the obstacle and refill filters enabled separately."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from edge_probe import HERE, PREVIOUS, read

sys.path.insert(0, str(HERE.parent / "refill-reach"))
from reach import CATALOG, load_packets


def choices(agent, race, setting):
    contact = agent.contact_patterns

    def one_map(mask, xs, rows, half_width, half_height, *, solid=False):
        # These widths identify the two call sites in this pinned planner.
        # Any additional use of the solid filter must have its own classification.
        if solid:
            assert (half_width, half_height) in ((7, 7), (8, 8), (9, 8))
            which = "refills" if (half_width, half_height) == (7, 7) else "obstacles"
            solid = setting in (which, "both")
        return contact(mask, xs, rows, half_width, half_height, solid=solid)

    result = {}
    catalog = None
    participant = agent.Agent()
    with patch.object(agent, "contact_patterns", one_map):
        for packet, restore in load_packets(race):
            catalog = packet.get(CATALOG, catalog)
            observation = restore()
            action = participant.step(observation, catalog)
            result[observation.frame] = [action.tool, action.params]
    assert list(result) == list(range(4, 2400, 4))
    return result


def compare(cameras, pair, candidate, kit):
    sys.path[:0] = [str(candidate), str(kit)]
    import agent

    ids = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest() == ids["trial"]["agent"]
    )
    edge = read(PREVIOUS / "edge-sensitivity.json")
    [original] = [
        n
        for n, seed in read(HERE / "courses.json")["primary"].items()
        if seed == edge["course"]
    ]
    road = pair.name
    races = {
        "reference": cameras / "reference" / original / (original + "-trial"),
        "live": cameras / "live" / original / (original + "-trial"),
        "baseline_race": pair / (road + "-release"),
        "filtered_race": pair / (road + "-trial"),
    }
    results = {}
    profiles = {}
    for label, path in races.items():
        recorded = {
            r["frame"]: [r["tool"], r["params"]]
            for line in (path / "turns.jsonl").read_bytes().splitlines()
            for r in [json.loads(line)]
        }
        variants = {
            s: choices(agent, path, s) for s in ("none", "obstacles", "refills", "both")
        }
        original_variant = "both" if label == "filtered_race" else "none"
        assert recorded == variants[original_variant]
        results[label] = variants
        profiles[label] = {
            s: sum(a != recorded[t] for t, a in actions.items())
            for s, actions in variants.items()
        }
    reference = results["baseline_race"]["none"]
    filtered = results["filtered_race"]["both"]
    first = next(t for t in reference if reference[t] != filtered[t])
    keys = {
        label: next(
            p["image"]
            for l in (races[label] / "packets.jsonl").read_bytes().splitlines()
            if (p := json.loads(l))["frame"] == first
        )
        for label in ("baseline_race", "filtered_race")
    }
    assert len(set(keys.values())) == 1
    checks = {}
    for t in (260, 476, first):
        labels = (
            ("baseline_race", "filtered_race") if t == first else ("reference", "live")
        )
        checks[str(t)] = {
            s: [results[label][s][t] for label in labels]
            for s in ("none", "obstacles", "refills", "both")
        }
    return {
        "road": read(pair / "trial-audit.json")["road"],
        "seed": read(HERE / "courses.json")["primary"][road],
        "first_native_different_reply": first,
        "camera_at_first_reply": keys["baseline_race"],
        "original_mismatches": profiles,
        "pictured_inputs": checks,
        "between_original_cameras": {
            s: [
                t
                for t, a in results["reference"][s].items()
                if a != results["live"][s][t]
            ]
            for s in ("none", "obstacles", "refills", "both")
        },
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("cameras", "pair", "candidate", "kit"):
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = compare(
        *(getattr(a, n).resolve() for n in ("cameras", "pair", "candidate", "kit"))
    )
    dest = HERE / "separate-maps.json"
    if a.check:
        assert read(dest) == data
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    print(data["first_native_different_reply"], data["between_original_cameras"])
