"""Reconcile actual organizer receipts and compute the declared paired decoder trial."""

import gzip
import json
from hashlib import sha256
from math import ceil
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def digest(data):
    return sha256(
        json.dumps(data, separators=(",", ":"), sort_keys=True).encode()
    ).hexdigest()


def p95(values):
    return sorted(values)[ceil(0.95 * len(values)) - 1]


def ms(ns):
    return round(ns / 1e6, 3)


def compare_game(data, ids, original):
    practice = data["practice"]
    assert (
        practice["notebook_sha256"] == ids["parent"]
        and practice["source_sha256"] == ids["parent_agent"]
    )
    assert practice["game"] == "asteroid_capitalist" and practice["seed"] == 708411611
    assert (
        practice["steps"]
        == len(data["captured"])
        == practice["decision_grid"]["observed_points"]
    )
    assert practice["agent_errors"] == practice["refused"] == practice["dropped"] == 0
    calls, waits = [], []
    records = {}
    for row, outer, turn in zip(
        data["captured"], data["outer"], data["turns"], strict=True
    ):
        obs, action, timing = row["obs"], row["action"], row["timing"]
        frame = obs["frame"]
        assert (
            frame == turn["frame"] == outer["frame"]
            and frame not in records
            and outer["ok"]
        )
        assert (
            obs["image"] == turn["image_sha256"] and obs["elapsed_s"] == turn["seconds"]
        )
        assert action["tool"] == turn["tool"] and action["params"] == turn["params"]
        assert obs["last_action"] == turn["previous"]
        assert isinstance(obs["frames"], list) and all(
            len(key) == 64 for _, key in obs["frames"]
        )
        start, end, cpu = timing["step"]
        assert (
            outer["agent_clock"]["start_ns"]
            <= start
            <= end
            <= outer["agent_clock"]["end_ns"]
        )
        assert cpu >= 0
        for name in ("prepare", "choice", "positions", "result"):
            if name in timing:
                left, right, use = timing[name]
                assert start <= left <= right <= end and use >= 0
        assert timing["prepare"][1] <= timing["choice"][0]
        if "positions" in timing:
            assert timing["choice"][1] <= timing["positions"][0]
        if "result" in timing:
            left, right, _ = timing["result"]
            assert timing["positions"][0] <= left <= right <= timing["positions"][1]
            assert type(timing["ready_at_read"]) is bool
            waits.append((right - left, timing["ready_at_read"], frame))
        calls.append(end - start)
        records[frame] = row
    focus = records.get(original["frame"])
    event = None
    if focus:
        t, obs, act = focus["timing"], focus["obs"], focus["action"]
        before = t.get("result")
        event = {
            "picture": obs["image"],
            "same_picture": obs["image"] == original["image_sha256"],
            "same_command": (act["tool"], act["params"])
            == (original["tool"], original["params"]),
            "inner_ms": ms(t["step"][1] - t["step"][0]),
            "cpu_ms": ms(t["step"][2]),
            "result_ms": ms(before[1] - before[0]) if before else None,
            "ready": t.get("ready_at_read"),
        }
    assets = {row["obs"]["image"] for row in records.values()}
    for row in records.values():
        for name in ("frames", "history"):
            assets.update(key for _, key in row["obs"][name])
    delays = []
    for receipt in practice["decision_grid"]["gap_receipts"]:
        frame = receipt["issued_frame"]
        clock = next(turn for turn in data["outer"] if turn["frame"] == frame)[
            "intervals"
        ]
        step = records[frame]["timing"]
        result = step.get("result")
        delays.append(
            {
                "frame": frame,
                "next": receipt["next_frame"],
                "received": receipt["received_frame"],
                "ready_to_agent_ms": ms(clock["ready_to_agent_ns"]),
                "callback_ms": ms(step["step"][1] - step["step"][0]),
                "future_result_ms": ms(result[1] - result[0]) if result else None,
                "elapsed_ms": ms(clock["elapsed_ns"]),
            }
        )
    return {
        "turns": len(records),
        "gaps": practice["decision_grid"]["unobserved_points"],
        "gap_evidence": delays,
        "pictured_dollars": practice["flight_earnings"]["confirmed_dollars"],
        "opening": data["turns"][0]["image_sha256"],
        "unique_jpegs": len(assets),
        "reads": len(waits),
        "unready": sum(not flag for _, flag, _ in waits),
        "maximum_result_ms": ms(max(d for d, _, _ in waits)),
        "callback_p95_ms": ms(p95(calls)),
        "frame_516": event,
        "actions": digest([row["action"] for row in records.values()]),
    }


def paired(data, games):
    assert (
        len(data["pairs"]) == 5
        and data["blocked"]["queued"]
        and data["blocked"]["running"]
        and data["blocked"]["distinct_positions"] > 1
    )
    costs = []
    for i, pair in enumerate(data["pairs"]):
        assert pair["order"] == (
            ["parent", "candidate"] if i % 2 == 0 else ["candidate", "parent"]
        )
        measures = {}
        for role in pair["order"]:
            samples = pair["sample"][role]
            assert set(samples) == set(games)
            wall, cpu = [], 0
            for host, ledger in samples.items():
                assert (
                    ledger["actions"] == games[host]["actions"]
                    and len(ledger["wall_ns"]) == games[host]["turns"]
                )
                assert ledger["process_cpu_ns"] > 0 and min(ledger["wall_ns"]) > 0
                wall += ledger["wall_ns"]
                cpu += ledger["process_cpu_ns"]
            measures[role] = {"p95": p95(wall), "cpu": cpu}
        costs.append(measures)
    ratios = {
        metric: median(c["candidate"][metric] / c["parent"][metric] for c in costs)
        for metric in ("p95", "cpu")
    }
    return ratios, {
        "blocked_worker": data["blocked"],
        "pairs": len(costs),
        "median_p95_ms": {
            r: ms(median(c[r]["p95"] for c in costs)) for r in ("parent", "candidate")
        },
        "process_cpu_ms": {
            r: ms(median(c[r]["cpu"] for c in costs)) for r in ("parent", "candidate")
        },
        "paired_p95_change_pct": round((ratios["p95"] - 1) * 100, 2),
        "paired_cpu_change_pct": round((ratios["cpu"] - 1) * 100, 2),
    }


def at_frame(path, frame):
    with gzip.open(path) as stream:
        return next(
            row for line in stream if (row := json.loads(line))["frame"] == frame
        )


def verify():
    ids = read(HERE / "identity.json")
    assert sha256((HERE / "decode.patch").read_bytes()).hexdigest() == ids["patch"]
    history = read(
        HERE.parent / "decision-timing/ordinary-practice/games/linux-witness.json.gz"
    )
    game = history["games"]["asteroid_capitalist"]
    [original] = [turn for turn in game["turns"] if turn["frame"] == 516]
    [clock] = [turn for turn in game["joined"] if turn["frame"] == 516]
    following = game["turns"][game["turns"].index(original) + 1]
    missing = list(
        range(
            516 + original["grid_frames"], following["frame"], original["grid_frames"]
        )
    )
    assert (
        missing == [520, 524, 528, 532]
        and following["previous"]["received_frame"] == 532
    )
    assert (
        original["image_sha256"]
        == "844761e70576341e01cacc1113760174e9c086599bc93892971a6e3a45cae3e3"
    )
    hosts = ("mac", "linux")
    games = {
        host: compare_game(read(HERE / (host + "-game.json.gz")), ids, original)
        for host in hosts
    }
    pairs = {host: paired(read(HERE / (host + "-pairs.json")), games) for host in hosts}
    prior = {}
    for role in ("linux-circuit", "linux-repeat"):
        folder = (
            HERE.parent
            / "cave-three-nine/selection/games"
            / role
            / "asteroid_capitalist"
        )

        turn = at_frame(folder / "turns.jsonl.gz", 516)
        call = at_frame(folder / "decision-timings.jsonl.gz", 516)
        assert all(turn[k] == original[k] for k in ("image_sha256", "tool", "params"))
        prior[role] = ms(call["agent_wall_ns"])
    historical_prefix = [
        (t["frame"], t["image_sha256"]) for t in game["turns"] if t["frame"] <= 516
    ]
    for host in hosts:
        actual = read(HERE / (host + "-game.json.gz"))["turns"]
        prefix = [(t["frame"], t["image_sha256"]) for t in actual if t["frame"] <= 516]
        games[host]["same_picture_sequence_through_516"] = prefix == historical_prefix
    pilot_data = {host: read(HERE / ("pilot-" + host + ".json.gz")) for host in hosts}
    pilots = {
        host: compare_game(data, ids, original) for host, data in pilot_data.items()
    }
    keys = ("frame", "image_sha256", "tool", "params")

    def prefix(turns):
        return [[turn[k] for k in keys] for turn in turns if turn["frame"] <= 516]

    assert prefix(pilot_data["linux"]["turns"]) == prefix(game["turns"])
    matched = {"identical_pictures_and_commands_through_516": len(historical_prefix)}
    assert (
        sha256((HERE / "frame-516.jpg").read_bytes()).hexdigest()
        == original["image_sha256"]
    )
    index = next(
        i for i, r in enumerate(pilot_data["linux"]["turns"]) if r["frame"] == 516
    )
    for host in hosts:
        extra = read(HERE / (host + "-original-pairs.json"))
        paired(extra, {"pilot-linux": pilots["linux"]})
        matched[host] = {
            role: ms(
                median(
                    pair["sample"][role]["pilot-linux"]["wall_ns"][index]
                    for pair in extra["pairs"]
                )
            )
            for role in ("parent", "candidate")
        }
    passed = pairs["linux"][0]["p95"] <= 0.9 and all(
        r["cpu"] <= 1.05 and r["p95"] <= 1.05 for r, _ in pairs.values()
    )
    return {
        "historical_frame_516": {
            "picture": original["image_sha256"],
            "callback_ms": ms(clock["agent_wall_ns"]),
            "calling_cpu_ms": ms(clock["agent_thread_cpu_ns"]),
            "following_frame": following["frame"],
            "missing": missing,
            "other_callback_ms_on_same_picture_and_command": prior,
        },
        "games": games,
        "pilot_games": pilots,
        "supplementary_frame_516_median_wall_ms": matched,
        "hosts": {host: pairs[host][1] for host in hosts},
        "timing_gate": passed,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
