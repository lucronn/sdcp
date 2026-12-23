"""Replay the five changed replies and exchange one measured planner input at a time."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import ImageChops

from expected_paths import HERE, read, unpack_archive
from freeze import inspect
from portable_results import parsed


def capture(agent, race, frames):
    calls = {}
    route = agent.track_course

    def traced(line, obstacles, refills, car, obs, speed, **settings):
        args = [line, obstacles, refills, car, obs, speed]
        plan = route(*args, **settings)
        if obs.frame in frames:
            assert obs.frame not in calls
            calls[obs.frame] = (args, settings, list(plan))
        return plan

    with patch.object(agent, "track_course", traced):
        replay = inspect(race, "trial", replay_only=True)
    assert replay["matches"] == 599
    for choice in replay["choices"]:
        if choice["frame"] in calls:
            plan = calls[choice["frame"]][2]
            expected = (
                [
                    "sequence",
                    {"steps": agent.race_key_steps(agent.RACE_KEYS[i] for i in plan)},
                ]
                if any(plan)
                else ["skip", {}]
            )
            assert choice["choice"] == expected
    assert set(calls) == frames
    return calls


def compare(agent, reference, live):
    turns = [
        {r["frame"]: [r["tool"], r["params"]] for r in parsed(race, "turns.jsonl")}
        for race in (reference, live)
    ]
    assert turns[0].keys() == turns[1].keys()
    changes = {f for f in turns[0] if turns[0][f] != turns[1][f]}
    first, second = [capture(agent, race, changes) for race in (reference, live)]
    result = {}
    for f in sorted(changes):
        a, settings, old = first[f]
        b, other_settings, new = second[f]
        assert settings == other_settings
        assert a[4].info["grid_frames"] == b[4].info["grid_frames"]
        masks = {}
        for kind, before, after in zip(
            ("stripe", "obstacles", "refills"), a[:3], b[:3], strict=True
        ):
            difference = ImageChops.difference(before, after)
            masks[kind] = {
                "pixels": before.width * before.height - difference.histogram()[0],
                "box": list(difference.getbbox() or []),
            }
        # track_course reads the observation clock, cadence and committed key program.
        # The two observations have the same clock and cadence at each comparison.
        assert a[4].frame == b[4].frame == f
        swaps = {}
        for name, indices in (
            ("stripe", [0]),
            ("obstacles", [1]),
            ("refills", [2]),
            ("car", [3]),
            ("committed_program", [4]),
            ("speed", [5]),
            ("car_and_refills", [2, 3]),
        ):
            left, right = a.copy(), b.copy()
            for i in indices:
                left[i], right[i] = right[i], left[i]
            swaps[name] = [
                list(agent.track_course(*left, **settings)),
                list(agent.track_course(*right, **settings)),
            ]
        result[str(f)] = {
            "seconds": f / a[4].info["fps"],
            "original": [old, new],
            "car": [list(a[3]), list(b[3])],
            "scroll": [a[5], b[5]],
            "mask_differences": masks,
            "swaps": swaps,
        }
    return result


def audit(current, previous, player, kit, scratch):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")["trial"]["agent"]
    )
    report = read(HERE / "results.json")
    [road] = [
        n
        for n, r in report["roads"].items()
        if not r["predicted_path"]["pictures_matched"]
    ]
    registration = read(HERE / "expected-paths.json")[road]
    old = read(HERE.parent / "sideways-before-up/archives.json")["groups"]
    [original] = [
        group[road]
        for group in old.values()
        if road in group and group[road]["sha256"] == registration["source_sha256"]
    ]
    measured = read(HERE / "archives.json")["groups"][
        report["roads"][road]["selected"]
    ][road]
    with TemporaryDirectory(dir=scratch) as tmp:
        before, after = [Path(tmp) / n for n in ("reference", "trial")]
        unpack_archive(original, previous / original["asset"], before)
        unpack_archive(measured, current / measured["asset"], after)
        role = road + "-trial"
        frames = compare(agent, before / role, after / role)
    return {
        "course": report["roads"][road]["seed"],
        "reference": original["sha256"],
        "measured": measured["sha256"],
        "replies_per_replay": 599,
        "changed_replies": frames,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    fields = ("current", "previous", "player", "kit", "scratch")
    for n in fields:
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    result = audit(*(getattr(a, n).resolve() for n in fields))
    out = HERE / "edge-sensitivity.json"
    if a.check:
        assert read(out) == result
    else:
        out.write_text(json.dumps(result, indent=2) + "\n")
    print(
        result["course"],
        len(result["changed_replies"]),
        "changed replies explained by recorded inputs",
    )
