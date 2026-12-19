"""Measure registered racing starts from the original organizer, thread and gateway records."""

import gzip
import json
import sys
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from runpy import run_path
from statistics import median

import polars as pl

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
CIRCUIT = BENCH / "maze-next-refill"
SPLIT = BENCH / "pictured-toggle-puzzle" / "split-grid-lines"
readings = run_path(str(CIRCUIT / "circuit.py"))["readings"]
ordinary = run_path(str(SPLIT.parent / "check_practice.py"))["check"]
selected = run_path(str(CIRCUIT / "circuit.py"))["check"]
compare = run_path(str(SPLIT.parent / "compare_practice.py"))["compare"]


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def times(turn, clock, call, session):
    assert all(clock[k] == v for k, v in call.items())
    assert (
        clock["ok"]
        and turn["frame"] == clock["frame"]
        and turn["seconds"] == clock["seconds"]
    )
    watch, agent = turn["gateway_clock"], call["agent_clock"]
    assert session == watch["session"] == agent["session"]
    stamps = (
        watch["request_start_ns"],
        watch["request_ready_ns"],
        agent["start_ns"],
        agent["end_ns"],
        watch["reply_ns"],
    )
    keys = ("prepare_ns", "ready_to_agent_ns", "agent_ns", "agent_to_return_ns")
    for key, left, right in zip(keys, stamps[:-1], stamps[1:], strict=True):
        assert right >= left and right - left == clock["intervals"][key]
    total = stamps[-1] - stamps[0]
    assert clock["intervals"]["elapsed_ns"] == total
    assert abs(round(turn["relay_ms"] * 1e6) - total) <= 501
    assert call["agent_wall_ns"] == agent["end_ns"] - agent["start_ns"]
    return {
        "thread_cpu_ms": call["agent_thread_cpu_ns"] / 1e6,
        "agent_ms": call["agent_wall_ns"] / 1e6,
        "request_to_agent_ms": (stamps[2] - stamps[0]) / 1e6,
        "ready_to_agent_ms": (stamps[2] - stamps[1]) / 1e6,
        "relay_ms": total / 1e6,
    }


def race(folder, tag, role, protocol, identity):
    source = folder / tag
    job = read(source / "job.json")
    assert (job["tag"], job["role"], job["games"], job["seconds"], job["exit"]) == (
        tag,
        role,
        "off_line",
        6,
        0,
    )
    start, ready, end = (
        job[k] for k in ("start_unix_ns", "ready_file_unix_ns", "end_unix_ns")
    )
    assert start < ready < end and abs((end - start) - job["elapsed_ns"]) < 100_000_000
    timing = json.loads(gzip.decompress((source / "episode.json.gz").read_bytes()))
    practice_raw = gzip.decompress((source / "practice.json.gz").read_bytes())
    ep, binding = json.loads(practice_raw), read(source / "participant.json")
    submitted = source / "submission.parquet"
    assert (
        digest(practice_raw) == binding["practice_sha256"]
        and digest(submitted.read_bytes()) == binding["submission_sha256"]
    )
    assert (
        job["notebook"]
        == timing["ready"]["notebook_sha256"]
        == ep["notebook_sha256"]
        == binding["notebook"]
        == identity["candidate"]
    )
    assert (
        ep["source_sha256"]
        == binding["modules"]["agent.py"]
        == identity["candidate_agent"]
    )
    assert binding["modules"].get("tile_toggle.py") == identity.get("module")
    assert (
        ep["practice_date"] == protocol["date"]
        and ep["practice_request_builder"] == "reuse-tool-catalog"
    )
    (detail,) = timing["official"]
    assert detail["game_id"] == ep["game"] == "off_line" and detail["status"] == "ok"
    assert (
        detail["seed"] == ep["seed"]
        and detail["render_stats"]["game_s"] == ep["game_s"] == 6
    )
    assert ep["wall_capped_s"] is None and pl.read_parquet(submitted).to_dicts() == [
        ep["gateway_row"]
    ]
    rows, clocks, calls = timing["turns"], timing["clocks"], timing["participant_calls"]
    assert (
        len(rows)
        == ep["steps"]
        == detail["steps"]
        == detail["cadence_stats"]["replies"]
    )
    expected = set(range(4, 120, 4))
    frames = [row["frame"] for row in rows]
    assert frames == sorted(set(frames)) and frames[0] == 4 and set(frames) <= expected
    missing = sorted(expected - set(frames))
    session = timing["ready"]["profile_clock"]["session"]
    assert session == ep["decision_timing"]["clock_session"]
    checks = [
        times(r, c, a, session) for r, c, a in zip(rows, clocks, calls, strict=True)
    ]
    assert all(
        r["frame"] / 20 == r["seconds"] and len(bytes.fromhex(r["image_sha256"])) == 32
        for r in rows
    )
    for prev, following in pairwise(rows):
        receipt = following["previous"]
        assert (
            receipt["tool"] == prev["tool"]
            and receipt["ok"]
            and receipt["frame"] == following["frame"]
        )
    files, photos = timing["pictures"], folder / "pictures"
    for h in files.values():
        assert digest((photos / (h + ".jpg")).read_bytes()) == h
    opening = files["opening/00004.jpg"]
    assert opening == rows[0]["image_sha256"] and (
        rows[0]["tool"],
        rows[0]["params"],
    ) == ("press_key", {"key": "Space"})
    assert rows[0]["race_screen"] == "menu"
    gaps = []
    for gap in ep["decision_grid"]["gap_receipts"]:
        i = frames.index(gap["issued_frame"])
        assert frames[i + 1] == gap["next_frame"]
        lost = list(range(frames[i] + 4, frames[i + 1], 4))
        assert set(lost) <= set(missing)
        assert len(lost) == sum(
            gap[k] for k in ("already_rendered", "wall_clock_only", "unresolved")
        )
        gaps.append(
            {
                "issued": frames[i],
                "missing": lost,
                "already_rendered": gap["already_rendered"],
                "wall_clock_only": gap["wall_clock_only"],
                "unresolved": gap["unresolved"],
                "timing_ms": checks[i],
            }
        )
    value, _, evidence, _ = readings("off_line", rows, ep, files, photos)
    assert evidence == "pictured racing score"
    errors = (
        detail["action_errors"]
        + detail["dropped"]
        + ep["agent_errors"]
        + sum(detail["cadence_stats"][k] for k in ("refused", "replaced", "dropped"))
    )
    return {
        "tag": tag,
        "seed": ep["seed"],
        "opening": opening,
        "session": session,
        "process_id": timing["ready"]["pid"],
        "start": start,
        "end": end,
        "ready_ms": (ready - start) / 1e6,
        "first": checks[0],
        "later_median_cpu_ms": median(c["thread_cpu_ms"] for c in checks[1:]),
        "missing": missing,
        "gaps": gaps,
        "turns": len(rows),
        "invalid_actions": errors,
        "pictured_points": value,
    }, rows


def host_summary(name, protocol, *, study=HERE, parent_identity=SPLIT / "identity.json", cpu_target=20):
    folder = study / name
    identities = {
        "parent": read(parent_identity),
        "trial": read(study / "identity.json"),
    }
    assert (
        identities["parent"]["candidate"] == protocol["parent"]
        and identities["trial"]["candidate"] == protocol["candidate"]
    )
    runs, pairs = [], []
    for n, order in enumerate(protocol["pair_order"], 1):
        by_role = {}
        for role in order:
            tag = f"{n:02}-{role}"
            value, rows = race(folder, tag, role, protocol, identities[role])
            by_role[role] = (value, {r["frame"]: r for r in rows})
            runs.append(value)
        p, old = by_role["parent"]
        t, new = by_role["trial"]
        assert p["opening"] == t["opening"] and p["seed"] == t["seed"]
        common = set(old) & set(new)
        pictures = [
            k for k in common if old[k]["image_sha256"] == new[k]["image_sha256"]
        ]
        same = sum(
            (old[k]["tool"], old[k]["params"]) == (new[k]["tool"], new[k]["params"])
            for k in pictures
        )
        pairs.append(
            {
                "pair": n,
                "same_pictures": len(pictures),
                "same_moves_on_same_pictures": same,
                "trial_cpu_delta_ms": t["first"]["thread_cpu_ms"]
                - p["first"]["thread_cpu_ms"],
                "trial_relay_delta_ms": t["first"]["relay_ms"] - p["first"]["relay_ms"],
            }
        )
    assert all(a["end"] <= b["start"] for a, b in pairwise(runs))
    assert len({r["session"] for r in runs}) == len(runs)
    summary = {}
    for role in identities:
        items = [r for r in runs if r["tag"].endswith(role)]
        summary[role] = {
            "first_median_ms": {
                k: round(median(r["first"][k] for r in items), 3)
                for k in items[0]["first"]
            },
            "median_ready_ms": round(median(r["ready_ms"] for r in items), 3),
            "median_later_cpu_ms": round(
                median(r["later_median_cpu_ms"] for r in items), 3
            ),
            "turns": sum(r["turns"] for r in items),
            "scheduled": len(items) * 29,
            "invalid_actions": sum(r["invalid_actions"] for r in items),
        }
    costs = {
        role: median(
            r["first"]["thread_cpu_ms"] for r in runs if r["tag"].endswith(role)
        )
        for role in identities
    }
    reduction = 100 * (1 - costs["trial"] / costs["parent"])
    wins = sum(pair["trial_cpu_delta_ms"] < 0 for pair in pairs)
    directory = folder / "ordinary"
    full = ordinary(directory, study / "identity.json")
    assert full == read(directory / "results.json")
    control = SPLIT / "selected-mac" if name == "mac" else CIRCUIT / "linux-control"
    reference = selected(control, CIRCUIT / "identity.json", "selected")
    clocks = json.loads(gzip.decompress((directory / "clocks.json.gz").read_bytes()))
    timed = {(g["game"], g["issued_frame"]): g for g in full["timed_gaps"]}
    intervals = []
    for game, records in clocks.items():
        for entry in records:
            gap = entry.get("following_gap")
            if not gap:
                continue
            item = timed[(game, entry["frame"])]
            stages = {
                k.removesuffix("_ns"): round(entry["intervals"][k] / 1e6, 3)
                for k in (
                    "prepare_ns",
                    "ready_to_agent_ns",
                    "agent_ns",
                    "agent_to_return_ns",
                )
            }
            count = gap["accounting"]
            assert (
                gap["count"]
                == item["missed_turns"]
                == sum(
                    count[k]
                    for k in ("already_rendered", "wall_clock_only", "unresolved")
                )
            )
            intervals.append(
                {
                    "game": game,
                    "issued_frame": entry["frame"],
                    "missed": gap["count"],
                    "already_rendered": count["already_rendered"],
                    "wall_clock_only": count["wall_clock_only"],
                    "unresolved": count["unresolved"],
                    "total_ms": item["round_trip_ms"],
                    "participant_cpu_ms": item["participant_thread_cpu_ms"],
                    "stages_ms": stages,
                    "longest_stage": max(stages, key=stages.get),
                }
            )
    assert len(timed) == len(intervals)

    shared = compare(control, directory)
    full_job = read(directory / "job.json")
    assert (
        full_job["notebook"] == protocol["candidate"]
        and full_job["games"] == "all"
        and full_job["exit"] == 0
    )
    assert full_job["start_unix_ns"] >= runs[-1]["end"]
    games = {
        k: {
            "selected_value": reference["games"][k]["value"],
            "trial_value": g["value"],
            "unit": g["unit"],
            "lower_bound": g["lower_bound"],
            "selected_turns": reference["games"][k]["delivered"],
            "trial_turns": g["delivered"],
            "missing": g["missing"],
            "same_pictures": shared["games"][k]["same_game_picture"],
            "same_moves_on_same_pictures": shared["games"][k][
                "same_control_on_same_picture"
            ],
        }
        for k, g in full["games"]["games"].items()
    }
    return {
        "arms": summary,
        "lower_cpu_pairs": wins,
        "first_cpu_reduction_percent": round(reduction, 2),
        "passed_cpu_target": wins >= 3 and reduction >= cpu_target,
        "pairs": pairs,
        "starts": runs,
        "circuit": {
            "delivered": full["games"]["delivered"],
            "clean": full["games"]["clean"],
            "timed_gaps": intervals,
            "games": games,
        },
    }


if __name__ == "__main__":
    protocol = read(HERE / "protocol.json")
    print(
        json.dumps(
            {
                host: host_summary(host, protocol)
                for host in (sys.argv[1:] or protocol["hosts"])
            },
            indent=2,
        )
    )
