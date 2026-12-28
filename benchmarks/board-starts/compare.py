"""Recheck the organizer clocks, input programs and pictured play in all four pairs."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import discs
import outcomes
from play import digest, read, save
from replay import CAMERA, FREEZE, READERS


FILES = ("practice.json", "gga_run_details.json", "submission.parquet", "turns.jsonl",
         "pictures.json", "camera-requests.jsonl")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clock(folder, case, notebook):
    game = read(folder / "practice.json")
    official, = read(folder / "gga_run_details.json")["per_game_results"]
    cadence, render = official["cadence_stats"], official["render_stats"]
    seconds, grid = case["seconds"], game["decision_grid"]
    steps = seconds * 5 - 1
    require(game["game"] == official["game_id"] == case["game"] and game["notebook_sha256"] == notebook
            and game["practice_date"] == case["date"] and game["practice_seed_salt"] == case["salt"]
            and game["seed"] == official["seed"] == case["seed"], "Wrong player or board")
    require(official["status"] == "ok" and render["headless"]
            and game["game_s"] == render["game_s"] == official["elapsed_s"] == seconds
            and game["wall_capped_s"] is render["wall_capped_s"] is None
            and game["last_observation_s"] == seconds - .2
            and game["steps"] == official["steps"] == grid["observed_points"] == cadence["replies"] == steps
            and official["picture_stats"]["drawn"] == seconds * 20
            and grid["first_frame"] == grid["grid_frames"] == 4 and grid["last_frame"] == steps * 4
            and grid["unobserved_points"] == grid["gaps"] == 0, "Incomplete clock")
    for card, names in (
        (game, ("refused", "agent_errors", "dropped")),
        (official, ("action_errors", "dropped")),
        (official["picture_stats"], ("late",)),
        (render, ("input_timeouts", "hangs", "observer_failures", "reader_lost")),
        (cadence, ("refused", "replaced", "dropped", "behind", "reloads", "relaunches")),
    ):
        for name in names:
            require(not card[name], "Organizer reported " + name)
    require(pl.read_parquet(folder / "submission.parquet").to_dicts() == [game["gateway_row"]]
            == [dict(game_id=case["game"], score=official["normalized_score"])], "Mismatched gateway output")
    return game, official


def receipt(packet, previous):
    frame = packet["frame"]
    ack = packet["last_action"]
    active = [p for p in packet["program"] if p["keys"] or p["buttons"]]
    if previous is None:
        require(not ack and not active, "Action present before first decision")
        return
    tool = previous["tool"]
    ran, got = ack["run_frame"], ack["received_frame"]
    require(ack["tool"] == tool and ack["ok"] is True and type(ran) is type(got) is int
            and frame - 4 < ran <= got <= ack["frame"] == frame
            and not any(ack.get(k) for k in ("error", "dropped", "refused", "notice", "replaced")),
            f"Missing or failed receipt at {frame}")
    params = previous["params"]
    keys = [params["key"]] if tool == "press_key" else []
    buttons = ["left"] if tool == "click" else []
    program = []
    if keys or buttons:
        program.append(dict(start_frame=frame, end_frame=frame + 2, keys=keys, buttons=buttons,
                            x=params.get("x"), y=params.get("y")))
    require(active == program and packet["held"]["keys"] == keys and packet["held"]["buttons"] == buttons,
            f"Unexpected delivered input at {frame}")


def verify(folder, name, case, role, notebook, benchmarks, turns):
    game, official = clock(folder, case, notebook)
    hashes, rows = [], []
    calls = Counter()
    byte_count = 0
    steps = game["steps"]
    for f, (row, _, packet, _, _) in zip(range(4, steps * 4 + 1, 4), turns(folder, steps), strict=True):
        info = packet["info"]
        require([info["width"], info["height"]] == case["viewport"] and info["fps"] == 20
                and info["grid_frames"] == 4 and all(info[k] == case[k] for k in ("controls", "description"))
                and not {"title", "game_id", "genre"}.intersection(info), "Unexpected player information")
        require(f == packet["frame"] and packet["elapsed_s"] == f / 20
                and [t for t, _ in packet["frames"]] == [i / 20 for i in range(f - 3, f + 1)]
                and packet["frames"][-1][1] == packet["image"]
                and row["image_bytes"] == len(packet["image"]), f"Missing image at {f}")
        receipt(packet, rows[-1] if rows else None)
        tool, params = row["tool"], row["params"]
        if tool == "press_key":
            require(params == {"key": row["key"]} and (row["key"] == case["key"] or name == "walk"
                    and row["key"] in ("ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight")), "Wrong key")
        elif tool == "click":
            require(name != "walk" and params.get("button", "left") == "left"
                    and 0 <= params["x"] < info["width"] and 0 <= params["y"] < info["height"], "Wrong click")
        else:
            require(tool == "skip" and params == {}, "Wrong action")
        hashes.extend(sha256(raw).hexdigest() for _, raw in packet["frames"])
        calls[tool] += 1
        rows.append(row)
        byte_count += row["image_bytes"]
    require(calls["skip"] == official["cadence_stats"]["skipped"]
            and game["frame_hashes"] == dict(frames=steps, jpeg_bytes=byte_count), "Inconsistent totals")
    card = dict(notebook=notebook, agent=game["source_sha256"], seed=case["seed"], steps=steps,
                pictures=len(hashes), unique=len(set(hashes)), first=hashes[0], receipts=steps - 1,
                browser=official["render_stats"]["browser"], longest_ms=max(r["relay_ms"] for r in rows),
                calls=dict(calls), gateway=game["gateway_row"], evidence={k: digest(folder / k) for k in FILES})
    if role == "parent":
        require(card["unique"] == 1 and calls["skip"] == steps, "Parent played through the title")
        return card
    starts = [r for r in rows if r["key"] == case["key"]]
    require(len(starts) == 1 and starts[0]["frame"] < steps * 4, "Expected one start with receipt")
    start = starts[0]["frame"]
    applied = rows[start // 4]["previous"]["run_frame"]
    first_move = next(r["frame"] for r in rows if r["tool"] != "skip" and r["frame"] != start)
    require(len(set(hashes[:applied])) == 1 and first_move >= start + 4, "Board input before start")
    reader = outcomes if name in ("walk", "field") else discs
    result = reader.score(name, folder, benchmarks)
    require(result["passed"] and applied < result["first_board"] <= first_move
            and result["opening"] != card["first"], "Missing board or insufficient play")
    return dict(card, start=start, applied=applied, first_move=first_move, outcome=result)


def compare(lab, benchmarks):
    from kaggle_evaluation.core.relay import Client

    freeze = lab / "freeze.json"
    require(digest(freeze) == FREEZE and digest(benchmarks / CAMERA) == READERS[CAMERA], "Different experiment")
    plan = read(freeze)
    camera = run_path(str(benchmarks / CAMERA))["camera_turns"]
    turns = partial(camera, serialize=partial(Client.serialize_request, None))
    games = {}
    for name, case in plan["cases"].items():
        pair = {}
        for role, notebook in plan["notebooks"].items():
            folder = lab / "pairs" / (name + "-" + role)
            pair[role] = verify(folder, name, case, role, notebook, benchmarks, turns)
        require(all(pair["parent"][k] == pair["trial"][k] for k in ("browser", "seed", "first", "steps")),
                "Different openings")
        games[name] = pair
        print(name, pair["trial"]["outcome"]["verified"], "verified", flush=True)
    return dict(freeze_sha256=FREEZE, games=games, passed=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Use the public referees with assertions enabled")
    sys.path.insert(0, str(args.kit.resolve()))
    save(args.output, compare(args.lab, args.benchmarks))
