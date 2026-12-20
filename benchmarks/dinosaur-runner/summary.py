"""Recheck every recorded external game and report head-to-head controls and clearances."""

import gzip
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from build_candidate import build as build_candidate
from build_control import PARENT
from build_control import build as build_control
from read_game import CASES, HERE, Game, game_over_reader, outcome, templates


def compare(parent, candidate):
    a, b = parent, candidate
    assert (
        a.practice["seed"] == b.practice["seed"]
        and a.practice["minutes"] == b.practice["minutes"]
    )
    common = sorted(a.controls.keys() & b.controls.keys())
    first = next((n for n in common if a.controls[n] != b.controls[n]), None)
    times = sorted(a.images.keys() & b.images.keys())
    common_before = [n for n in times if first is not None and n <= first]
    changed_after = next(
        (
            n
            for n in times
            if first is not None and n > first and a.images[n] != b.images[n]
        ),
        None,
    )
    return dict(
        first_changed_control=first,
        controls_at_difference=[a.controls[first], b.controls[first]]
        if first
        else None,
        same_picture_at_difference=a.images[first] == b.images[first]
        if first
        else None,
        common_pictures_through_difference=len(common_before),
        identical_pictures_through_difference=sum(
            a.images[n] == b.images[n] for n in common_before
        ),
        identical_controls=sum(a.controls[n] == b.controls[n] for n in common),
        common_controls=len(common),
        common_picture_times=len(times),
        all_identical_pictures=sum(a.images[n] == b.images[n] for n in times),
        first_different_picture_after_changed_control=changed_after,
        same_final_picture=a.images[max(a.images)] == b.images[max(b.images)],
    )


def verified_inputs():
    ident = lambda name: json.loads((HERE / name).read_bytes())
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        assert build_control(PARENT, out / "start.ipynb") == ident("start-only.json")
        assert build_candidate(PARENT, out / "short.ipynb") == ident("candidate.json")
    baseline = ident("protocol.json")
    receipt = [ident(host + "-kit.json") for host in ("mac", "linux")]
    assert {r["host"] for r in receipt} == {"Darwin", "Linux"}
    assert all(r["upstream"] == baseline["files"] for r in receipt)
    for k in ("registry", "sdk_source_count", "sdk_sha256"):
        assert receipt[0][k] == receipt[1][k]
    assert receipt[0]["registry"]["default_viewport"] == [800, 600] and list(
        receipt[0]["registry"]["games"]
    ) == ["field-a"]
    for field in ("description", "controls"):
        assert receipt[0]["registry"]["games"]["field-a"][field] == baseline[field]
    prev = ident("chromium-prototype.json")
    video = (HERE / "chromium-prototype.mp4").read_bytes()
    assert sha256(video).hexdigest() == prev["video"]["sha256"] and len(video) == int(
        prev["video"]["size"]
    )


def compare_courses(original, other):
    """Compare ground obstacles ahead of the runner, below the clouds and above the floor."""
    different = []
    frames = range(80, 121)
    for frame in frames:
        masks = [
            np.asarray(game.picture(frame).convert("L").crop((125, 220, 795, 251)))
            < 145
            for game in (original, other)
        ]
        if np.count_nonzero(masks[0] != masks[1]) >= 80:
            different.append(frame)
    return dict(
        sampled_frames=len(frames),
        different_frames=different,
        seeds=[g.practice["seed"] for g in (original, other)],
    )


def report():
    verified_inputs()
    fonts, terminal = templates(), game_over_reader()
    runs, matched, hosts = {}, {}, {}
    for host in ("mac", "linux"):
        stored = {}
        for name in CASES:
            case = host + "-" + name
            game = Game(HERE / (case + ".tar.xz"))
            runs[case], _ = outcome(game, name, fonts, terminal)
            stored[name] = game
        matched[host] = {
            key: compare(stored[a], stored[b])
            for key, a, b in (
                ("start_only", "control", "installed"),
                ("repair", "endurance", "repair"),
                ("date_repeat", "reserve-installed", "reserve-candidate"),
                ("independent", "fresh-installed", "fresh-candidate"),
                ("original", "installed", "original-candidate"),
            )
        }
        courses = {
            key: compare_courses(stored["endurance"], stored[name])
            for key, name in (
                ("date_repeat", "reserve-installed"),
                ("independent", "fresh-installed"),
            )
        }
        assert not courses["date_repeat"]["different_frames"]
        assert courses["independent"]["different_frames"]
        matched[host]["pictured_courses"] = courses
        installed, short, reserve, trial, original, original_short = (
            runs[host + "-" + k]
            for k in (
                "endurance",
                "repair",
                "fresh-installed",
                "fresh-candidate",
                "installed",
                "original-candidate",
            )
        )
        none_lost = all(
            not any(
                s[k]
                for k in (
                    "missing_turns",
                    "missing_pictures",
                    "dropped",
                    "replaced",
                    "refused",
                    "callback_errors",
                )
            )
            for key, s in runs.items()
            if key.startswith(host + "-")
        )
        first = installed["first_game_over"]
        assert first is not None
        repair_pass = (
            short["first_game_over"] is None or short["first_game_over"] > first
        ) and short["peak_readable_distance"] > installed["peak_readable_distance"]

        def no_lower(a, b):
            return b["peak_readable_distance"] >= a["peak_readable_distance"] and len(
                b["clearances"]
            ) >= len(a["clearances"])

        hosts[host] = dict(
            complete_clean_delivery=none_lost,
            passed_original_collision=repair_pass,
            held_out_no_regression=no_lower(reserve, trial),
            original_no_regression=no_lower(original, original_short),
        )
    trace = json.loads(gzip.decompress((HERE / "failure-trace.json.gz").read_bytes()))
    by_frame = {r["frame"]: r for r in trace}
    evidence = {}
    for f in (748, 764, 780):
        row = by_frame[f]
        assert row["output"] == "sequence" and row["wait"] == 0
        evidence[f] = dict(
            estimated_contact_s=row["contact"],
            estimated_gap_to_next_s=row["candidates"][1][0] - row["contact"],
        )
    return {
        "games": runs,
        "comparisons": matched,
        "criteria": hosts,
        "installed_mac_approaches": evidence,
        "external_checks_passed": all(all(h.values()) for h in hosts.values()),
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
