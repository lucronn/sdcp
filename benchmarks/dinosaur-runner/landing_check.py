"""Verify the pictured collision, change in airtime and the intervening landing forecast."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from build_candidate import build
from build_control import PARENT
from read_game import HERE, Game, game_over_reader, outcome, templates
from summary import compare, compare_courses


def ink(game, frame, box):
    return np.asarray(game.picture(frame).convert("L").crop(box)) < 145


def head(game, frame):
    lane = ink(game, frame, (45, 70, 80, 259))
    rows = np.flatnonzero(lane.sum(axis=1) >= 6)
    return int(rows[0] + 70) if len(rows) else None


def host_case(host, fonts, terminal):
    old, short, landing = (
        Game(HERE / f"{host}-{k}.tar.xz") for k in ("endurance", "repair", "landing")
    )
    runs = [
        outcome(data, k, fonts, terminal)[0]
        for data, k in zip(
            (old, short, landing), ("endurance", "repair", "landing"), strict=True
        )
    ]
    old_run, short_run, trial = runs
    assert old_run["first_game_over"] == short_run["first_game_over"] == 782
    assert old_run["last_reading"][1] == short_run["last_reading"][1] == 366
    assert old.images[782] == short.images[782]
    grounded = {}
    for game, role in ((old, "installed"), (short, "short")):
        arrivals = []
        for a, b in ((758, 768), (774, 781)):
            stand = next(f for f in range(a, b + 1) if head(game, f) == 211)
            arrivals.append(stand)
        grounded[role] = arrivals
    assert grounded == {"installed": [765, 781], "short": [763, 779]}
    area = (112, 195, 795, 255)
    same_before = [
        f
        for f in range(776, 782)
        if np.array_equal(ink(old, f, area), ink(landing, f, area))
    ]
    crossing = next(
        (
            p
            for p in trial["clearances"]
            if 775 <= p["approach"] <= 782 and p["behind"] > 782
        ),
        None,
    )
    difference = compare(short, landing)
    none_lost = clean(trial)
    passes = (
        crossing is not None
        and len(same_before) == 6
        and trial["peak_readable_distance"] > 366
        and none_lost
    )
    return dict(
        grounded_frames=grounded,
        installed_collision_picture=old.images[782],
        candidate_picture_at_collision=landing.images[782],
        identical_obstacle_strips=same_before,
        witnessed_cactus_pass=crossing,
        first_comparison=difference,
        result=trial,
        failure_course_pass=passes,
    )


def clean(run):
    return not any(
        run[k]
        for k in (
            "missing_turns",
            "missing_pictures",
            "dropped",
            "replaced",
            "refused",
            "callback_errors",
        )
    )


def report(require_followup=True):
    with TemporaryDirectory() as tmp:
        assert build(PARENT, Path(tmp) / "landing.ipynb", landing=True) == json.loads(
            (HERE / "landing.json").read_bytes()
        )
    fonts, terminal = templates(), game_over_reader()
    hosts = {host: host_case(host, fonts, terminal) for host in ("mac", "linux")}
    passed = all(r["failure_course_pass"] for r in hosts.values())
    result = dict(hosts=hosts, both_passed_failure_course=passed)
    if passed and require_followup:
        for h, r in hosts.items():
            parent, candidate, original, repeat = (
                Game(HERE / f"{h}-{tag}.tar.xz")
                for tag in (
                    "landing-reserve-installed",
                    "landing-reserve",
                    "installed",
                    "landing-original",
                )
            )
            registered = [
                "landing-reserve-installed",
                "landing-reserve",
                "installed",
                "landing-original",
            ]
            before, after, old, new = [
                outcome(g, k, fonts, terminal)[0]
                for g, k in zip(
                    (parent, candidate, original, repeat), registered, strict=True
                )
            ]
            r.update(
                independent_layout=compare_courses(original, parent),
                reserve_installed=before,
                reserve_candidate=after,
                reserve_comparison=compare(parent, candidate),
                original_candidate=new,
                original_comparison=compare(original, repeat),
            )
            assert r["independent_layout"]["different_frames"]
            r["transfer_pass"] = all(clean(v) for v in (before, after, new)) and all(
                b["peak_readable_distance"] >= a["peak_readable_distance"]
                and len(b["clearances"]) >= len(a["clearances"])
                for a, b in ((before, after), (old, new))
            )
        result["both_passed_transfer"] = all(r["transfer_pass"] for r in hosts.values())
    return result


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
