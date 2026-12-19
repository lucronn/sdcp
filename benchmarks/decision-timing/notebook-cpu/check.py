"""Rejoin the clocks and compare matched flights from the organizer's original records."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path[:0] = [str(BENCH / "unfamiliar-paddle"), str(BENCH / "ship-motion")]
from check_circuits import circuit
from check_external import contents
from practice_hud import pictured_panel, read_panel

BLOCKS = BENCH / "falling-blocks/placement"
GAME = "asteroid_capitalist"


def milliseconds(ns):
    return round(ns / 1_000_000, 3)


def percentile_ns(values):
    return sorted(values)[(len(values) * 95 + 99) // 100 - 1]


def p95_ms(values):
    return milliseconds(percentile_ns(values))


def clock_trace(turns, events, published):
    rows = list(turns.values())
    assert [r["frame"] for r in rows] == sorted(turns)
    latest = -1
    session = rows[0]["gateway_clock"]["session"]
    gaps, arrivals = [], []
    for index, (turn, event, record) in enumerate(
        zip(rows, events, published, strict=True)
    ):
        frame = turn["frame"]
        assert frame == event["frame"] == record["frame"]
        assert event["seconds"] == record["seconds"] == turn["seconds"]
        assert event["ok"] and all(event[k] == record[k] for k in event)
        gw, ag = turn["gateway_clock"], event["agent_clock"]
        assert gw["session"] == ag["session"] == session
        marks = [
            gw["request_start_ns"],
            gw["request_ready_ns"],
            ag["start_ns"],
            ag["end_ns"],
            gw["reply_ns"],
        ]
        assert latest <= marks[0] and marks == sorted(marks)
        latest = marks[-1]
        prep, transit, decision, returned = [b - a for a, b in zip(marks, marks[1:])]
        wall = marks[-1] - marks[0]
        assert decision == event["agent_wall_ns"] and event["agent_thread_cpu_ns"] >= 0
        assert sum([prep, transit, decision, returned]) == wall
        assert record["intervals"] == dict(
            prepare_ns=prep,
            ready_to_agent_ns=transit,
            agent_ns=decision,
            agent_to_return_ns=returned,
            elapsed_ns=wall,
            preparation_cpu_ns=gw["preparation_cpu_ns"],
        )
        assert abs(turn["relay_ms"] - wall / 1e6) <= 0.000501
        arrivals.append(transit)
        if index + 1 < len(rows):
            next_row = rows[index + 1]
            receipt = next_row["previous"]
            assert (
                receipt["ok"]
                and receipt["tool"] == turn["tool"]
                and receipt["frame"] == next_row["frame"]
            )
            missing = list(range(frame + 4, next_row["frame"], 4))
            if missing:
                gaps.append(
                    dict(
                        after=frame,
                        missing=missing,
                        next_frame=next_row["frame"],
                        rendered_at=receipt["run_frame"],
                        counted_at=receipt["received_frame"],
                        round_trip_ms=milliseconds(wall),
                        prepare_ms=milliseconds(prep),
                        ready_to_agent_ms=milliseconds(transit),
                        agent_ms=milliseconds(decision),
                        agent_thread_cpu_ms=milliseconds(event["agent_thread_cpu_ns"]),
                        return_ms=milliseconds(returned),
                    )
                )
    return gaps, arrivals


def records(raw):
    return [json.loads(line) for line in raw.splitlines()]


def compare_flights(left, right):
    common = sorted(left.keys() & right.keys())

    def first_difference(key):
        return next((f for f in common if key(left[f]) != key(right[f])), None)

    picture = first_difference(lambda r: r["image_sha256"])
    action = first_difference(lambda r: (r["tool"], r["params"]))
    cash = next(
        (
            f
            for f in common
            if type(left[f].get("cash")) is int
            and type(right[f].get("cash")) is int
            and left[f]["cash"] != right[f]["cash"]
        ),
        None,
    )
    paired = [
        f for f in sorted(left.keys() | right.keys()) if picture is None or f < picture
    ]
    equal_prefix = 0
    for frame in paired:
        if (
            frame not in left
            or frame not in right
            or (left[frame]["tool"], left[frame]["params"])
            != (right[frame]["tool"], right[frame]["params"])
        ):
            break
        equal_prefix += 1
    return dict(
        common_turns=len(common),
        same_opening_turns=equal_prefix,
        first_different_picture_frame=picture,
        first_different_action_frame=action,
        first_different_cash_frame=cash,
        cash_when_first_different=[left[cash].get("cash"), right[cash].get("cash")]
        if cash
        else None,
    )


def historical():
    ids = json.loads((BLOCKS / "identity.json").read_bytes())
    clocks = contents(HERE / "historical-clocks.tar.xz")
    review = {}
    for group in ("first", "repeat"):
        games, traces = {}, {}
        for role, identity in (("control", ids["parent"]), ("trial", ids["candidate"])):
            tag = f"{group}-{role}"
            if group == "first":
                path = (
                    BENCH / "growing-trail/vacated" if role == "control" else BLOCKS
                ) / "linux-trial.tar.xz"
                result, turns = circuit(path, identity)
            else:
                path = BLOCKS / "repeats" / (role + "-" + GAME + ".tar.xz")
                result, turns = circuit(path, identity, {GAME})
            record = result["games"][GAME]
            traces[role] = turns[GAME]
            gaps, arrivals = clock_trace(
                turns[GAME],
                records(clocks[tag + "/agent-timings.jsonl"]),
                records(clocks[tag + "/decision-timings.jsonl"]),
            )
            games[role] = dict(
                seed=record["seed"],
                dollars=record["outcome"]["dollars"],
                turns=record["turns"],
                missing=record["missed"],
                ready_to_agent_p95_ms=p95_ms(arrivals),
                gaps=gaps,
            )
        assert games["control"]["seed"] == games["trial"]["seed"]
        difference = compare_flights(traces["control"], traces["trial"])
        at = difference["first_different_cash_frame"]
        for role in games:
            jpeg = clocks[f"{group}-{role}/first-different-cash.jpg"]
            assert sha256(jpeg).hexdigest() == traces[role][at]["image_sha256"]
            assert read_panel(pictured_panel(jpeg))["cash"] == traces[role][at]["cash"]
        review[group] = dict(games=games, comparison=difference)
    return review


def expand(mask):
    cpus = set()
    for part in mask.split(","):
        low, _, high = part.partition("-")
        cpus.update(range(int(low), int(high or low) + 1))
    return cpus


def measured_masks(files, mode, notebook):
    if "live-cpus.json" not in files:
        return None
    snap = json.loads(files["live-cpus.json"])
    assert (
        snap["mode"] == mode
        and snap["notebook"] == notebook
        and snap["renderer_processes"] > 0
    )
    available = set(snap["caller_cpus"])
    assert len(available) == 4 and set(snap["thread_masks"]) == {
        "gateway",
        "renderer",
        "notebook",
    }
    for role, masks in snap["thread_masks"].items():
        permitted = available
        if mode == "split":
            permitted = (
                {max(available)} if role == "notebook" else available - {max(available)}
            )
        assert masks and all(count > 0 for count in masks.values())
        assert set().union(*(expand(mask) for mask in masks)) == permitted, (
            role,
            masks,
        )
    return snap["thread_masks"]


def flight_pairs(supplement=False):
    rules = json.loads((HERE / "protocol.json").read_bytes())
    if supplement:
        extra = json.loads((HERE / "supplement.json").read_bytes())["runs"]
        rules["runs"] = [run for run in rules["runs"] if run[1] != extra[0][1]] + extra
    ids = json.loads((BLOCKS / "identity.json").read_bytes())
    assert rules["notebook"] == ids["candidate"]
    samples, pooled, by_date, sources = {}, {"shared": [], "split": []}, {}, {}
    for tag, day, mode in rules["runs"]:
        archive = HERE / "runs" / (tag + ".tar.xz")
        result, turns = circuit(
            archive, rules["notebook"], {GAME}, rules["seconds"], practice_date=day
        )
        assert (
            result["served"]["agent"] == ids["agent"]
            and result["served"]["falling_blocks"] == ids["module"]
        )
        files = contents(archive)
        practice = json.loads(files["practice.json"])
        assert (
            practice["practice_date"] == day
            and practice["practice_request_builder"] == "reuse-tool-catalog"
        )
        assert not practice["wall_capped_s"]
        game = result["games"][GAME]
        masks = measured_masks(files, mode, rules["notebook"])
        gaps, delays = clock_trace(
            turns[GAME],
            records(files["notebook/agent-timings.jsonl"]),
            records(files["decision-timings.jsonl"]),
        )
        pooled[mode].extend(delays)
        samples[tag] = dict(
            seed=game["seed"],
            mode=mode,
            dollars=game["outcome"]["dollars"],
            turns=game["turns"],
            missing=game["missed"],
            ready_to_agent_p95_ms=p95_ms(delays),
            gaps=gaps,
            thread_masks=masks,
            episode_wall_seconds=practice["rendering"]["episode_wall_s"],
            errors={k: game[k] for k in ("refused", "errors", "dropped")},
        )
        by_date.setdefault(day, {})[mode] = tag
        sources[tag] = turns[GAME]
    comparisons, points, delivered = {}, [], []
    for day, pair in by_date.items():
        shared, split = (samples[pair[m]] for m in ("shared", "split"))
        assert shared["seed"] == split["seed"]
        left, right = (sources[pair[m]] for m in ("shared", "split"))
        assert left[4]["image_sha256"] == right[4]["image_sha256"]
        comparisons[day] = compare_flights(left, right)
        points.append(split["dollars"] >= shared["dollars"])
        delivered.append(split["turns"] >= shared["turns"])
    assert len(by_date) == 2
    misses = {
        m: sum(s["missing"] for s in samples.values() if s["mode"] == m) for m in pooled
    }
    p95 = {m: p95_ms(v) for m, v in pooled.items()}

    qualified = dict(
        earnings_on_each_date=all(points),
        turns_on_each_date=all(delivered),
        fewer_total_misses=misses["split"] < misses["shared"],
        reduced_pooled_p95=percentile_ns(pooled["split"])
        <= rules["threshold_p95_ratio"] * percentile_ns(pooled["shared"]),
        clean=not any(any(v["errors"].values()) for v in samples.values()),
        all_live_masks_measured=all(v["thread_masks"] for v in samples.values()),
    )
    return dict(
        runs=samples,
        comparisons=comparisons,
        organizer_seeds=sorted({s["seed"] for s in samples.values()}),
        opening_pictures=sorted({rows[4]["image_sha256"] for rows in sources.values()}),
        pooled_p95_ms=p95,
        pooled_max_ready_to_agent_ms={
            mode: milliseconds(max(values)) for mode, values in pooled.items()
        },
        total_misses=misses,
        criteria=qualified,
        screen_passed=all(qualified.values()),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", choices=("history", "pairs", "matched"))
    study = cli.parse_args().study
    print(
        json.dumps(
            historical() if study == "history" else flight_pairs(study == "matched"),
            indent=2,
        )
    )
