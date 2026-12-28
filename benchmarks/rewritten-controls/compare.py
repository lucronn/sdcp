"""Rebuild the organizer requests and judge the four pairs from their photographed outcomes."""

from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from runpy import run_path
import sys

import numpy as np


driver = run_path(str(Path(__file__).with_name("play.py")))
read = driver["read"]
digest = driver["digest"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def readers(benchmarks, kit):
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client
    from gga.protocol import validate

    serialize = partial(Client.serialize_request, None)
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    board = run_path(str(benchmarks / "board-starts/compare.py"))
    pointer = run_path(str(benchmarks / "pointer-openings/play_openings.py"))
    drag = pointer["load_referee"](benchmarks)
    memory = run_path(str(benchmarks / driver["MEMORY"] / "fresh.py"))
    import audit_camera

    headings = (memory["labels"]() | read(memory["HERE"].parent / "headings.json")
                | read(memory["HERE"].parents[1] / "four-sampled-colors/headings.json"))
    restart = benchmarks / driver["RESTART"]
    sys.path.insert(0, str(restart))
    flight = run_path(str(restart / "report.py"))
    inputs = run_path(str(benchmarks / "early-flight/live.py"))["verify_inputs"]
    return dict(board=board, camera=camera, serialize=serialize, validate=validate, pointer=pointer,
                drag=drag, memory=audit_camera, headings=headings, flight=flight, flight_inputs=inputs)


def score_memory(folder, case, notebook, tools):
    reader = tools["memory"]
    # The original judge expects the old wording. Use the frozen controls for
    # that equality check, keeping its independent hard-mode and camera checks.
    original = reader.controls_for
    try:
        reader.controls_for = lambda mode: case["controls"]
        result = reader.registered_case(folder, "hard", "player", tools["headings"],
                                        {"player": {"notebook": notebook}}, serialize=tools["serialize"])
    finally:
        reader.controls_for = original
    events = [dict(frame=following["first"], count=level["level"])
              for level, following in pairwise(result["rounds"]) if level["completed"]]
    require(result["completed"] == len(events), "Incomplete memory level evidence")
    return dict(count=len(events), events=events, rounds=result["rounds"], actions=result["actions"])


def score_flight(folder, case, digits, tools):
    masks = {int(n): np.unpackbits(np.frombuffer(bytes.fromhex(bits), dtype=np.uint8)).reshape(32, 24).astype(bool)
             for n, bits in digits.items()}
    scored, _, _ = tools["flight"]["score"](folder, masks, tools["serialize"], case["seconds"])
    events = []
    for title, life in zip(scored["titles"], scored["lives"]):
        require(title["accepted_starts"] and title["end"] < life["changes"][0]["frame"]
                and life["changes"][0]["score"] == 0, "Flight without a witnessed launch and zero")
        for change in life["changes"]:
            if change["score"] > len(events):
                events.append(dict(frame=change["frame"], count=change["score"]))
    require(len(events) == (scored["best"] or 0), "Incomplete flight counter")
    return dict(count=len(events), events=events, titles=scored["titles"], lives=scored["lives"])


def score_pointer(folder, case, rows, tools):
    pointer, ref = tools["pointer"], tools["drag"]
    game = case["game"]
    pointer["GAMES"][game].update(controls=case["controls"], description=case["description"])
    frames = pointer["read_camera"](ref, game, folder, rows)
    first, opening = pointer["opening"](ref, game, rows, frames)
    if not opening["verified"]:
        require(all(frame["title"] and not frame["lamps"] for frame in frames.values()),
                "Play without an accepted start")
        return dict(count=0, events=[], opening=opening)
    if game == "drop":
        lights = {tick: image["lamps"] for tick, image in frames.items()}
        attempts = [ref.check_drop(rows, i, lights) for i, row in enumerate(rows) if row["tool"] == "drag"]
        verified = [d for d in attempts if d["verified"]]
        require([d["placed"] for d in verified] == list(range(1, rows[-1]["lamps"] + 1))
                and all(before <= after for before, after in pairwise(lights.values())),
                "Unexplained placement light")
    else:
        attempts = [pointer["check_shot"](ref, rows, i, frames) for i, row in enumerate(rows)
                    if i != first and row["tool"] == "click"]
        verified = [shot for shot in attempts if shot["verified"]]
        marks = frames[rows[-1]["frame"]]["marks"]
        require([shot["lane"] for shot in verified] == [i + 1 for i, mark in enumerate(marks) if mark == "H"]
                and all(b["marks"].startswith(a["marks"]) for a, b in pairwise(frames.values())),
                "Unexplained hit light")
    events = [dict(frame=attempt["first_lit"], count=i) for i, attempt in enumerate(verified, 1)]
    return dict(count=len(events), events=events, opening=opening, attempts=attempts)


def verify_receipt(packet, previous, name, board):
    # Flight checks the precise duration and offset of each pulse separately.
    # A drag remains active over skip replies, unlike an ordinary click.
    if previous is None or name in ("memory", "aim") or (name == "drag" and previous["tool"] == "press_key"):
        board["receipt"](packet, previous)
    else:
        frame, ack = packet["frame"], packet["last_action"]
        ran, received = ack["run_frame"], ack["received_frame"]
        require(ack["tool"] == previous["tool"] and ack["ok"] is True and type(ran) is type(received) is int
                and frame - 4 < ran <= received <= ack["frame"] == frame
                and not any(ack.get(k) for k in ("error", "dropped", "refused", "notice", "replaced")),
                f"Invalid receipt at frame {frame}")
    if previous and previous["tool"] in ("click", "drag"):
        params = previous["params"]
        require(packet["held"]["pointer"] == [params["x"], params["y"]], "Pointer delivery differs")


def verify(folder, name, case, notebook, digits, tools):
    board = tools["board"]
    practice, official = board["clock"](folder, case, notebook)
    steps = practice["steps"]
    camera = tools["camera"](folder, steps, tools["serialize"])
    rows, images = [], []
    calls, wires = Counter(), sha256()
    for tick, (row, context, packet, _, _) in zip(range(4, steps * 4 + 1, 4), camera, strict=True):
        info = packet["info"]
        require(info["fps"] == row["fps"] == 20 and info["grid_frames"] == row["grid_frames"] == 4
                and [info["width"], info["height"]] == case["viewport"]
                and info["remaining_s"] == round(case["seconds"] - tick / 20, 1)
                and not {"title", "genre", "game_id"}.intersection(info)
                and all(info[key] == case[key] for key in ("controls", "description")), "Wrong instructions or clock")
        require(packet["frame"] == tick and packet["elapsed_s"] == tick / 20
                and [seconds for seconds, _ in packet["frames"]] == [n / 20 for n in range(tick - 3, tick + 1)]
                and packet["frames"][-1][1] == packet["image"] and len(packet["image"]) == row["image_bytes"]
                and 0 <= row["relay_ms"] < 200, f"Late reply or incomplete camera at {tick}")
        verify_receipt(packet, rows[-1] if rows else None, name, board)
        tool, params = row["tool"], row["params"]
        require(tools["validate"](tool, params, *case["viewport"]) == params, "Invalid SDK action")
        require(row["key"] == params.get("key"), "Key differs from action")
        if name == "drag" and packet["held"]["buttons"]:
            require(tool == "skip", "Interrupted drag")
        calls[tool] += 1
        images.extend(sha256(data).hexdigest() for _, data in packet["frames"])
        wires.update(bytes.fromhex(context["wire_sha256"]))
        rows.append(row)
    require(calls["skip"] == official["cadence_stats"]["skipped"] and not any(practice["missed_reply_clocks"].values())
            and practice["frame_hashes"] == dict(frames=steps, jpeg_bytes=sum(r["image_bytes"] for r in rows)),
            "Reply or image totals differ")

    if name == "flight":
        tools["flight_inputs"](folder, practice, official, case)
        outcome = score_flight(folder, case, digits, tools)
    elif name == "memory":
        outcome = score_memory(folder, case, notebook, tools)
    else:
        outcome = score_pointer(folder, case, rows, tools)
    outcome["target"] = case["target"]
    nonempty = [r["frame"] for r in rows if r["tool"] != "skip"]
    start = nonempty[0] if nonempty else None
    applied = rows[start // 4]["previous"]["run_frame"] if start and start < steps * 4 else None
    card = dict(notebook=notebook, agent=practice["source_sha256"], seed=case["seed"], steps=steps,
                pictures=len(images), unique=len(set(images)), first=images[0], receipts=steps - 1,
                browser=official["render_stats"]["browser"], longest_ms=max(r["relay_ms"] for r in rows),
                calls=dict(calls), gateway=practice["gateway_row"], ordered_requests=wires.hexdigest(),
                evidence={key: digest(folder / key) for key in board["FILES"]}, start=start, applied=applied,
                first_move=nonempty[1] if len(nonempty) > 1 else None, outcome=outcome,
                target_met=outcome["count"] >= case["target"])
    return card, images, [(row["tool"], row["params"]) for row in rows]


def compare(lab, benchmarks, kit):
    require(__debug__, "The public camera readers need assertions")
    plan = driver["check"](lab, benchmarks)
    tools = readers(benchmarks, kit)
    games, matching = {}, {}
    for name, case in plan["cases"].items():
        pair, cameras, actions = {}, {}, {}
        for role, book in plan["notebooks"].items():
            folder = lab / "pairs" / f"{name}-{role}"
            pair[role], cameras[role], actions[role] = verify(folder, name, case, book, plan["digits"], tools)
        require(all(pair["parent"][key] == pair["trial"][key] for key in ("first", "steps", "seed", "browser")),
                f"Different initial conditions in {name}")
        decisions = zip(actions["parent"], actions["trial"], strict=True)
        first = next((4 * i for i, (a, b) in enumerate(decisions, 1) if a != b), None)
        images = zip(cameras["parent"], cameras["trial"], strict=True)
        prefix = next((i for i, (a, b) in enumerate(images) if a != b), len(cameras["parent"]))
        require(prefix >= 4, f"Opening camera differs for {name}")
        matching[name] = dict(first_different_action=first, matching_prefix=prefix,
                              matched_through_change=prefix >= (first or len(cameras["parent"])))
        games[name] = pair
        print(name, pair["parent"]["outcome"]["count"], pair["trial"]["outcome"]["count"], flush=True)
    for role in plan["notebooks"]:
        require(len({pair[role]["agent"] for pair in games.values()}) == 1, "Player changed between games")
    totals = {key: sum(card[key] for pair in games.values() for card in pair.values())
              for key in ("steps", "pictures", "receipts")}
    require(totals == dict(steps=1342, pictures=5368, receipts=1334), "Incomplete pairs")
    achieved = {role: sum(pair[role]["target_met"] for pair in games.values()) for role in plan["notebooks"]}
    gained = [name for name, pair in games.items() if pair["trial"]["target_met"] and not pair["parent"]["target_met"]]
    return dict(freeze_sha256=digest(lab / "freeze.json"), games=games, matching=matching, totals=totals,
                achieved=achieved, gained=gained, passed=achieved["trial"] >= 3 and len(gained) >= 2)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    report = compare(args.lab, args.benchmarks, args.kit)
    driver["save"](args.output, report)
    sys.exit(0 if report["passed"] else 1)
