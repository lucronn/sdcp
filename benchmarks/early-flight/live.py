"""Freeze the early-flight pairs, check one retained game, or score all six cameras."""

from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


FLIGHT = Path("painted-flight-20310401")
KIT = FLIGHT / "launch-response/established-actor/pictured-restart/moving-scorecard/mac/kit-july14"
STUDY = Path("flapping-gaps/painted-course")
RESTART = STUDY / "documented-start/launch-response/established-actor/pictured-restart"
CELLS = Path("submission-output/compact-policy-sources/notebook_imports.py")
PARENT = "67e4b636aee1bf57422f7e35e17c7904d269358ba0a96949fbab467ecefe04f6"
KIT_SHA = "2281d573d84abc0fd75e92d4558e96c8936f5f0db51de824021dbb9bd44305f6"
ROLES = ("parent", "trial")
CASES = {
    "july14": ("painted-title-july14-v1", 60, ROLES),
    "a": ("painted-retry-dec28-a", 45, ROLES[::-1]),
    "b": ("painted-retry-dec28-b", 45, ROLES),
}
FILES = ("turns.jsonl", "camera-requests.jsonl", "pictures.json", "practice.json",
         "gga_run_details.json", "submission.parquet", "notebook/listening.json")


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, value):
    raw = json.dumps(value, indent=2, allow_nan=False) + "\n"
    with path.open("x") as stream:
        stream.write(raw)


def settings(runs, benchmarks):
    kit = runs / KIT
    files = {str(p.relative_to(kit)): digest(p) for p in kit.rglob("*")
             if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts}
    require(sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() == KIT_SHA, "Changed July 14 kit")
    sources = [CELLS, STUDY / "audit.py", STUDY / "counter.py", STUDY / "counter-examples.json",
               RESTART / "report.py", RESTART / "ending.py", RESTART / "moving-scorecard/measure.py",
               Path("unfamiliar-paddle/play.py"), Path("unfamiliar-paddle/camera_replay.py")]
    cases = {case: dict(date="2031-07-14", salt=salt, seed=crc32(f"{salt}:course".encode()),
                        seconds=seconds, order=list(order)) for case, (salt, seconds, order) in CASES.items()}
    return dict(kit=KIT_SHA, viewport=[928, 696], cases=cases,
                readers={str(p): digest(benchmarks / p) for p in sources})


def player(book, benchmarks):
    cells = run_path(str(benchmarks / CELLS))["python_cells"]
    emitted = list(cells(read(book)))
    modules = {name: sha256(body).hexdigest() for name, body in emitted}
    require(len(modules) == len(emitted) and "flap_flight.py" in modules, "Invalid notebook modules")
    return dict(notebook=digest(book), modules=modules)


def freeze(args):
    plan = settings(args.runs, args.benchmarks)
    plan["players"] = {role: player(getattr(args, role), args.benchmarks) for role in ROLES}
    old, new = plan["players"].values()
    require(old["notebook"] == PARENT and old["notebook"] != new["notebook"], "Unexpected player pair")
    write(args.output, plan)
    print(digest(args.output), plan["cases"])


def check_clock(folder, case, player):
    import polars as pl

    practice = read(folder / "practice.json")
    official, = read(folder / "gga_run_details.json")["per_game_results"]
    cadence, render = official["cadence_stats"], official["render_stats"]
    seconds = case["seconds"]
    steps = seconds * 5 - 1
    installed = folder / "notebook"
    require(read(installed / "listening.json")["notebook_sha256"] == practice["notebook_sha256"] == player["notebook"]
            and practice["source_sha256"] == player["modules"]["agent.py"]
            and {p.name: digest(p) for p in installed.glob("*.py")} == player["modules"], "Different installed player")
    require(practice["game"] == official["game_id"] == "course" and official["status"] == "ok"
            and practice["practice_date"] == case["date"] and practice["practice_seed_salt"] == case["salt"]
            and practice["seed"] == official["seed"] == case["seed"], "Wrong course or seed")
    grid = practice["decision_grid"]
    require(practice["minutes"] * 60 == practice["game_s"] == render["game_s"] == official["elapsed_s"] == seconds
            and practice["wall_capped_s"] is render["wall_capped_s"] is None and render["headless"]
            and practice["last_observation_s"] == seconds - .2 and official["picture_stats"]["drawn"] == seconds * 20
            and grid["observed_points"] == practice["steps"] == official["steps"] == cadence["replies"] == steps
            and (grid["first_frame"], grid["grid_frames"], grid["last_frame"]) == (4, 4, steps * 4)
            and grid["gaps"] == grid["unobserved_points"] == 0, "Incomplete game or decision schedule")
    for record, fields in (
        (practice, ("agent_errors", "dropped", "refused")), (official, ("action_errors", "dropped")),
        (cadence, ("refused", "dropped", "replaced", "behind", "reloads", "relaunches")),
        (render, ("input_timeouts", "hangs")), (official["picture_stats"], ("late",)),
    ):
        for key in fields:
            require(record[key] == 0, "Organizer reported " + key)
    require(not render["observer_failures"] and not render["reader_lost"], "Camera failure")
    require(pl.read_parquet(folder / "submission.parquet").to_dicts() == [practice["gateway_row"]]
            == [dict(game_id="course", score=official["normalized_score"])], "Gateway result mismatch")
    return practice, official


def action(row):
    """The controller may delay a one-frame flap within the current four-frame interval."""
    tool, params = row["tool"], row["params"]
    if tool == "skip" and not params and row["key"] is None:
        return None
    if tool == "press_key" and params == {"key": "Space"} and row["key"] == "Space":
        return 0, 2
    if tool == "sequence" and row["key"] is None:
        delay = params["steps"][0]["duration_frames"]
        if type(delay) is int and 1 <= delay <= 3 and params == {"steps": [
            {"keys": [], "duration_frames": delay}, {"keys": ["Space"], "duration_frames": 1},
            {"keys": [], "duration_frames": 0},
        ]}:
            return delay, 1
    raise Invalid(f"Unexpected flight input at frame {row['frame']}")


def verify_inputs(folder, practice, official, registry):
    packets = read(folder / "pictures.json")
    requests = map(json.loads, (folder / "camera-requests.jsonl").read_bytes().splitlines())
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    first = packets[0]["info"]
    require((first["width"], first["height"], first["fps"], first["grid_frames"]) == (928, 696, 20, 4)
            and all(first[k] == registry[k] for k in ("controls", "description"))
            and not {"game_id", "title", "genre"}.intersection(first) and not rows[0]["previous"],
            "Unexpected opening or controls")
    schedule = range(4, practice["steps"] * 4 + 1, 4)
    previous = None
    for f, row, packet, request in zip(schedule, rows, packets, requests, strict=True):
        fields = request["fields"]
        require(row["frame"] == packet["frame"] == request["frame"] == f and row["fps"] == 20
                and row["grid_frames"] == 4 and row["seconds"] == packet["seconds"] == f / 20
                and [t for t, _ in packet["recent"]] == [n / 20 for n in range(f - 3, f + 1)]
                and packet["image"] == packet["recent"][-1][1] == row["image_sha256"]
                and fields["info"] == dict(first, remaining_s=round(practice["game_s"] - f / 20, 1))
                and fields["last_action"] == row["previous"] and 0 <= row["relay_ms"] < 200,
                f"Clock, camera or reply mismatch at {f}")
        if f > 4:
            ack = row["previous"]
            ran, received = ack["run_frame"], ack["received_frame"]
            require(ack["ok"] is True and ack["frame"] == f and ack["tool"] == rows[f // 4 - 2]["tool"]
                    and type(ran) is type(received) is int and f - 4 <= ran <= received < f
                    and ack["error"] is None and not any(ack.get(k) for k in ("dropped", "refused", "notice", "replaced")),
                    f"Unconfirmed input at {f}")
        active = [p for p in fields["program"] if p["keys"] or p["buttons"]]
        expected = []
        if previous:
            delay, width = previous
            expected.append(dict(keys=["Space"], buttons=[], x=None, y=None, start_frame=f + delay,
                                 end_frame=f + delay + width))
        held = ["Space"] if previous and previous[0] == 0 else []
        require(active == expected and packet["held"] == dict(keys=held, buttons=[], pointer=None),
                f"Different delivered program at {f}")
        previous = action(row)
    counts = Counter(row["tool"] for row in rows)
    require(counts["skip"] == official["cadence_stats"]["skipped"]
            and practice["frame_hashes"] == dict(frames=len(rows), jpeg_bytes=sum(r["image_bytes"] for r in rows)),
            "Inconsistent action or picture totals")
    return dict(actions=dict(counts), receipts=len(rows) - 1, max_reply_ms=max(r["relay_ms"] for r in rows),
                rendered=official["picture_stats"]["drawn"], browser=official["render_stats"]["browser"])


def score(folder, case, player, registry, reader, templates, serialize):
    practice, official = check_clock(folder, case, player)
    timing = verify_inputs(folder, practice, official, registry)
    # The public counter restores every serialized request and verifies the original JPEG hashes.
    result, turns, pics = reader["score"](folder, templates, serialize, case["seconds"])
    recoveries = []
    for i, life in enumerate(result["lives"]):
        window = result["titles"][i]
        launch = window["accepted_starts"]
        zero = life["changes"][0]
        require(launch and zero["score"] == 0 and window["end"] < zero["frame"],
                "No accepted launch followed by a pictured zero")
        if not i:
            continue
        retry = next((f for f in reversed(turns) if window["start"] - 12 <= f < window["start"]
                      and turns[f]["tool"] == "press_key"), None)
        require(retry and retry + 4 < window["start"], "No accepted restart before the new title")
        recoveries.append(dict(request=retry, receipt=turns[retry + 4]["previous"], title=window["start"],
                               launch=launch[-1]["frame"], zero=zero["frame"], life=i + 1))
    peaks = [life["peak"] for life in result["lives"]]
    require(peaks, "No pictured flight")
    result.update(timing, peaks=peaks, total=sum(peaks), recoveries=recoveries,
                  evidence={name: digest(folder / name) for name in FILES})
    return result, turns, pics


def compare_pair(records, reader):
    a, b = records["parent"], records["trial"]
    change = reader["split"](a, b)
    require(a[0]["browser"] == b[0]["browser"] and a[2][1] == b[2][1], "Different browser or opening")
    require((a[2] == b[2]) if change is None else
            change["earlier_cameras_match"] and change["same_camera"] and change["prior_action_schedules_match"],
            "Pictures diverge before the first different control")
    return dict(parent=a[0], trial=b[0], first_different_action=change,
                matching_pictures=sum(b[2][f] == key for f, key in a[2].items()))


def target_recovery(pair, turns):
    change = pair["first_different_action"]
    if not change or not 524 <= change["decision"] <= 544:
        return False
    frame = change["decision"]
    if change["left"]["tool"] != "skip" or change["right"] != dict(tool="press_key", params={"key": "Space"}):
        return False
    recovery = next((r for r in pair["trial"]["recoveries"] if r["life"] == 4), None)
    if not recovery or recovery["request"] < frame:
        return False
    requests = [f for f in turns if frame <= f < recovery["title"] and turns[f]["tool"] == "press_key"]
    pair["target_requests"] = requests
    return (requests == [frame] or len(requests) == 2 and requests[1] - frame >= 20) and (
        pair["parent"]["peaks"][:3] == pair["trial"]["peaks"][:3] and pair["trial"]["peaks"][2] == 0)


def verify(args):
    plan = read(args.freeze)
    require(all(plan[k] == v for k, v in settings(args.runs, args.benchmarks).items()), "Frozen inputs changed")
    require(plan["players"]["parent"]["notebook"] == PARENT, "Unexpected predecessor")
    kit = args.runs / KIT
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client

    reader = run_path(str(args.benchmarks / RESTART / "moving-scorecard/measure.py"))
    refs = reader["templates"](args.runs / FLIGHT)
    registry = read(kit / "games.json")["games"]["course"]
    serialize = partial(Client.serialize_request, None)

    def evaluate(name, role):
        return score(args.pairs / f"{name}-{role}", plan["cases"][name], plan["players"][role],
                     registry, reader, refs, serialize)

    if args.mode == "check":
        print(json.dumps(evaluate(args.case, args.role)[0], indent=2, allow_nan=False))
        return
    result = dict(freeze_sha256=digest(args.freeze), referee=digest(Path(__file__)), games={}, reasons=[])
    games, reasons = result["games"], result["reasons"]
    for case in CASES:
        try:
            records = {role: evaluate(case, role) for role in ROLES}
            games[case] = compare_pair(records, reader)
            if case == "july14":
                recovered = target_recovery(games[case], records["trial"][1])
        except Exception as error:
            reason = str(error) if isinstance(error, (Invalid, ValueError)) else type(error).__name__
            reasons.append(f"{case}: {reason}")
    result["eligible"] = not reasons
    if result["eligible"]:
        target = games["july14"]
        fresh = {role: sum(games[k][role]["total"] for k in ("a", "b")) for role in ROLES}
        gates = dict(recovered=recovered, higher_target=target["trial"]["total"] > target["parent"]["total"],
                     fresh_total=fresh["trial"] >= fresh["parent"])
        for case, pair in games.items():
            gates["best_" + case] = pair["trial"]["best"] >= pair["parent"]["best"]
        result.update(gates=gates, fresh_total=fresh)
        reasons.extend(k for k, passed in gates.items() if not passed)
    result["passed"] = not reasons
    write(args.output, result)
    print(result.get("gates"), reasons)
    raise SystemExit(0 if result["passed"] else 1 if result["eligible"] else 2)


def main():
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    for name in ("freeze", "check", "compare"):
        mode = modes.add_parser(name)
        fields = ("parent", "trial") if name == "freeze" else ("freeze", "pairs")
        for field in ("runs", "benchmarks", *fields):
            mode.add_argument(field, type=Path)
        if name == "check":
            mode.add_argument("case", choices=CASES)
            mode.add_argument("role", choices=ROLES)
        else:
            mode.add_argument("output", type=Path)
    args = cli.parse_args()
    if args.mode == "freeze":
        freeze(args)
    else:
        verify(args)


if __name__ == "__main__":
    main()
