"""Audit the original SDK pictures, actions, timing journals, native counters and controls."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import re
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from play import BASE, BENCH, HERE, HOSTED, ORDERS, digest, read

sys.path[:0] = [
    str(BENCH / "unfamiliar-paddle"),
    str(BENCH / "decision-timing/ordinary-practice"),
    str(BENCH / "decision-timing/decision-grid"),
    str(BENCH / "racing-health/queued-refill"),
]
from audit_game import check_receipt
from check_circuits import PUBLIC_GAMES, circuit, compare
from check_external import contents
from practice_timing import following_gap, reply_intervals

SELECTED = read(BASE / "package.json")
KIT = read(HOSTED / "inputs.json")
READER = "9ae07c56bb88a37b8b8cd98b29352eb67dc8da7da83cebfe74cd28367adc79d8"


def lines(raw):
    return [json.loads(line) for line in raw.splitlines()]


def environment(folder, platform, candidate):
    suite = read(folder / "suite.json")
    assert suite["package"] == candidate
    count = candidate["installed_tests"]
    summary, blank, verdict = suite["summary"]
    assert re.fullmatch(rf"Ran {count} tests in [0-9.]+s", summary)
    assert (blank, verdict) == ("", "OK")
    assert re.fullmatch("[a-f0-9]{64}", suite["test_log_sha256"])
    setup = read(folder / "environment.json")
    assert setup["platform"] == platform and setup["reader"] == READER
    assert setup["files"] == len(KIT["files"]) and setup["sdk"] == KIT["commit"]
    stats = read(folder / "tables.json")
    assert stats["bytes"] == 196608
    assert stats["digest"] == "e4c2a5f99b7b86958b5d08a04744ed8f9e9e50a0066260b191641e1441521436"
    for role in ("selected", "trial"):
        samples = stats["cpu_ns"][role]
        assert len(samples) == 50 and min(samples) > 0
        assert median(samples) / 1000 == stats["median_us"][role]
    return stats["median_us"]


def inspect(folder, tag, role, game, seconds, candidate):
    run = read(folder / (tag + ".json"))
    package = SELECTED if role == "selected" else candidate
    assert (run["role"], run["game"], run["seconds"]) == (role, game, seconds)
    assert run["notebook"] == package["notebook"] and run["helpers"] == package["native_helpers"]
    path = folder / (tag + ".tar.xz")
    assert digest(path) == run["sha256"]
    names = PUBLIC_GAMES if game == "all" else {game}
    card, games = circuit(path, run["notebook"], names, seconds, practice_date="2026-12-23")
    assert card["served"]["agent"] == package["agent"]
    files = contents(path)
    practice = json.loads(files["practice.json"])
    native = json.loads(files["gga_run_details.json"])["per_game_results"]
    for episode, sdk in zip(practice.get("episodes", [practice]), native, strict=True):
        name = episode["game"]
        assert episode["practice_seed_salt"] == "selected-entry-dec23"
        assert name == sdk["game_id"] and episode["seed"] == sdk["seed"]
        turns = list(games[name].values())
        assert all(row["grid_frames"] == 4 and row["fps"] == 20 for row in turns)
        stats = card["games"][name]
        ack = sum(
            check_receipt(x, y)
            and y["previous"]["frame"] == (y["previous"]["received_frame"] // 4 + 1) * 4
            for x, y in zip(turns, turns[1:])
        )
        errors = [stats["refused"], stats["dropped"], stats["errors"], sdk["action_errors"]]
        cadence = sdk["cadence_stats"]
        errors += [cadence[k] for k in ("refused", "dropped", "replaced", "reloads", "relaunches")]
        assert cadence["replies"] == len(turns)
        picture = episode["practice_score"]["picture"]
        if picture:
            prefix = f"games/{name}/" if game == "all" else ""
            assert sha256(files[prefix + picture["image"]]).hexdigest() == picture["sha256"]
        stats.update(
            receipts=ack, drawn=sdk["picture_stats"]["drawn"],
            input_timeouts=sdk["render_stats"]["input_timeouts"],
            practice_value=episode["practice_score"]["value"],
            missing_frames=sorted(set(range(4, seconds * 20, 4)) - games[name].keys()),
        )
        stats["clean"] = (
            ack == len(turns) - 1 and not any(errors) and not stats["input_timeouts"]
            and stats["drawn"] == seconds * 20
        )
    return run, card["games"], games, files


def stages(pair):
    clock = pair["intervals"]
    cpu = pair["agent_thread_cpu_ns"]
    return dict(
        prepare_ms=clock["prepare_ns"] / 1e6, to_callback_ms=clock["ready_to_agent_ns"] / 1e6,
        callback_ms=clock["agent_ns"] / 1e6, cpu_ms=cpu / 1e6,
        callback_less_thread_cpu_ms=(clock["agent_ns"] - cpu) / 1e6,
        return_ms=clock["agent_to_return_ns"] / 1e6,
    )


def opening(folder, tag, role, candidate):
    job, results, games, files = inspect(folder, tag, role, "off_line", 6, candidate)
    turns = list(games["off_line"].values())
    raw = lines(files["notebook/agent-timings.jsonl"])
    joined = lines(files["decision-timings.jsonl"])
    gaps = []
    for index, (turn, event, pair) in enumerate(zip(turns, raw, joined, strict=True)):
        assert all(pair[k] == value for k, value in event.items())
        assert event["frame"] == turn["frame"] and event["seconds"] == turn["seconds"]
        assert event["ok"] and event["agent_thread_cpu_ns"] >= 0
        assert turn["relay_ms"] == pair["relay_ms"]
        assert reply_intervals(turn, event, job["session"]) == pair["intervals"]
        gap = following_gap(turn, turns[index + 1]) if index + 1 < len(turns) else None
        assert pair.get("following_gap") == gap
        if gap:
            gaps.append(dict(
                issued_frame=turn["frame"], next_frame=turns[index + 1]["frame"],
                missed=gap["count"], run_frame=gap["receipt"]["run_frame"],
                received_frame=gap["receipt"]["received_frame"], execution_frame=gap["receipt"]["frame"],
                elapsed_ms=pair["intervals"]["elapsed_ns"] / 1e6, **stages(pair),
            ))
    first = turns[0]
    second = turns[1] if len(turns) > 1 else {}
    receipt = second.get("previous", {})
    assert first["frame"] == 4 and not first["previous"]
    assert sha256(files["opening/00004.jpg"]).hexdigest() == first["image_sha256"]
    assert job["started_ns"] <= job["agent_file_ns"] <= job["ready_ns"]
    startup = (job["ready_ns"] - job["started_ns"]) / 1e6
    clock = joined[0]["intervals"]
    race = results["off_line"]
    render = json.loads(files["gga_run_details.json"])["per_game_results"][0]["render_stats"]
    return dict(
        role=role, trial_id=tag, first_picture=first["image_sha256"],
        first_command=[first["tool"], first["params"]], next_frame=second.get("frame"),
        run_frame=receipt.get("run_frame"), received_frame=receipt.get("received_frame"),
        execution_frame=receipt.get("frame"),
        startup_ms=startup, game_load_s=render["load_s"], first_ms=clock["elapsed_ns"] / 1e6,
        startup_plus_reply_ms=startup + clock["elapsed_ns"] / 1e6,
        **stages(joined[0]), gaps=gaps, practice=race,
    ), games, job["session"]


def starts(root, platform, candidate):
    table_cost, rows, pairs, sessions = {}, [], [], set()
    for order, roles in ORDERS.items():
        folder = root / order
        table_cost[order] = environment(folder, platform, candidate)
        pair = {}
        for i, role in enumerate(roles, 1):
            row, moves, session = opening(folder, f"{i}-{role}", role, candidate)
            assert session not in sessions
            sessions.add(session)
            row["order"] = order
            rows.append(row)
            pair[role] = row, moves
            if i % 2:
                continue
            (old, left), (new, right) = pair["selected"], pair["trial"]
            common = compare(left, right)["off_line"]
            complete = not (old["practice"]["missed"] or new["practice"]["missed"])
            good = (
                old["first_picture"] == new["first_picture"]
                and old["first_command"] == new["first_command"] == ["press_key", {"key": "Space"}]
                and old["practice"]["seed"] == new["practice"]["seed"]
                and new["practice"]["practice_value"] >= old["practice"]["practice_value"]
                and old["practice"]["clean"] and new["practice"]["clean"]
                and new["practice"]["missed"] == 0 and new["next_frame"] == new["execution_frame"] == 8
                and new["first_ms"] <= 150
                and (not complete or common["same_move"] == common["same_picture"] == 29)
            )
            pairs.append(dict(order=order, complete=complete, passed=good, **common))
    keys = ("startup_ms", "first_ms", "startup_plus_reply_ms", "game_load_s", "prepare_ms",
            "to_callback_ms", "callback_ms", "cpu_ms", "callback_less_thread_cpu_ms", "return_ms")
    medians = {
        role: {key: median(r[key] for r in rows if r["role"] == role) for key in keys}
        for role in ("selected", "trial")
    }
    old, new = medians["selected"], medians["trial"]
    checks = dict(
        table_cpu=all(t["trial"] < t["selected"] for t in table_cost.values()),
        callback_cpu=new["cpu_ms"] <= old["cpu_ms"] * .90,
        relay=new["first_ms"] < old["first_ms"],
        launch=new["startup_plus_reply_ms"] <= old["startup_plus_reply_ms"] * 1.10 + 100,
        gameplay=all(p["passed"] for p in pairs),
    )
    return dict(checks=checks, medians=medians, table_us=table_cost, pairs=pairs, starts=rows)


def controls(root, reference, candidate):
    for group in ("circuit", "minute"):
        environment(root / group, "linux", candidate)
    _, games, moves, _ = inspect(root / "circuit", "circuit", "trial", "all", 30, candidate)
    _, minute, _, _ = inspect(root / "minute", "minute", "trial", "cavebots", 60, candidate)
    pin = read(BASE / "entry-archives.json")["ubuntu"]
    assert digest(reference) == pin["sha256"]
    baseline = {}
    with ZipFile(reference) as archive:
        prior = json.loads(archive.read("circuit/practice.json"))
        assert prior["notebook_sha256"] == SELECTED["notebook"]
        for episode in prior["episodes"]:
            game = episode["game"]
            assert episode["seed"] == games[game]["seed"]
            turns = lines(archive.read(f"circuit/games/{game}/turns.jsonl"))
            baseline[game] = {t["frame"]: t for t in turns}
            games[game]["prior_value"] = episode["practice_score"]["value"]
    comparison = compare(baseline, moves)
    delivered = all(r["clean"] and not r["missed"] for r in [*games.values(), *minute.values()])
    reproduced = all(
        comparison[g]["same_picture"] == comparison[g]["same_move"] == 149
        and row["practice_value"] == row["prior_value"] for g, row in games.items()
    )
    return dict(circuit=games, minute=minute["cavebots"], comparison=comparison,
                delivered=delivered, reproduced=reproduced)


def verify(root, reference, candidate, pins):
    jobs = pins["ubuntu"]["artifacts"]
    assert set(jobs) == {*ORDERS, "circuit", "minute"}
    for group, metadata in jobs.items():
        receipt = read(root / "ubuntu" / group / "suite.json")
        assert receipt["test_log_sha256"] == metadata["test_log_sha256"]
        assert metadata["installed_tests"] == candidate["installed_tests"]
    mac = starts(root / "mac", "darwin", candidate)
    ubuntu = starts(root / "ubuntu", "linux", candidate)
    tests = controls(root / "ubuntu", reference, candidate)
    eligible = (all(mac["checks"].values()) and all(ubuntu["checks"].values())
                and tests["delivered"] and tests["reproduced"])
    return dict(notebook=candidate["notebook"], installed_tests=candidate["installed_tests"],
                development_eligible=eligible, mac=mac, ubuntu=ubuntu, controls=tests)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("first_ubuntu", type=Path)
    cli.add_argument("--prepared", action="store_true")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with Python assertions enabled")
    variant = HERE / "prepared" if args.prepared else HERE
    pins = read(variant / "archives.json")
    candidate = read(variant / "package.json")
    assert digest(args.records) == pins["sha256"]
    with TemporaryDirectory() as scratch:
        with ZipFile(args.records) as archive:
            archive.extractall(scratch)
        result = verify(Path(scratch), args.first_ubuntu, candidate, pins)
    print(json.dumps(result, indent=2, allow_nan=False))
