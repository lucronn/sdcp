"""Delay the first road hop once at the practice gateway, keeping both notebooks unmodified."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache, partial
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import sleep
from unittest.mock import patch


REGISTRATION = "edafe6beadc77d981e99c10c572f55fc12d35a30a460185519eff58d4341beb3"
PARENT = "c81683654d1c15579ee4da5d97fe278567c49f8eb1f013a2d2bc00ad79938546"
DELAY_S = 0.25
HOP = {"key": "ArrowUp", "hold_ms": 50}
ROLES = ("parent", "candidate")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def registered(benchmarks, kit):
    reg = benchmarks / "road-crossing/rematch/registration.json"
    require(digest(reg) == REGISTRATION, "Changed road registration")
    plan = read(reg)
    stage = run_path(str(benchmarks / "independent-circuit/circuit.py"))
    require(stage["sdk"](kit) == plan["sdk"], "Changed organizer SDK")
    case = plan["cases"]["cross"]
    require(case["seed"] == 3387493509 and case["seconds"] == 30, "Changed practice case")
    return stage, plan, case


def play(args):
    stage, plan, case = registered(args.benchmarks, args.kit)
    require(digest(args.source / "practice_notebook.py") == plan["practice"], "Changed practice runner")
    require(digest(args.book) == args.pin, "Unexpected notebook")
    with TemporaryDirectory() as work:
        kit = Path(work) / "kit"
        stage["staged_kit"](args.kit, kit, case)
        sys.path[:0] = [str(args.source), str(kit)]
        os.environ.update(GGA_ROOT=str(kit), GGA_HEADLESS="1", GGA_GAMES="cross", GGA_MINUTES="0.5")
        from gga.game import Game

        handle = Game.handle_tool
        delayed = False

        def deliver(game, name, params, *rest, **options):
            nonlocal delayed
            if name == "press_key" and not delayed:
                require(params == HOP, "Unexpected first key")
                delayed = True
                sleep(DELAY_S)
            return handle(game, name, params, *rest, **options)

        runner = run_path(str(args.benchmarks / "unfamiliar-paddle/play.py"))["play"]
        with patch.object(Game, "handle_tool", deliver):
            runner(args.source, kit, args.book, args.out, "cross", 0.5, case["date"], case["salt"])
        require(delayed and read(args.out / "notebook/listening.json")["notebook_sha256"] == args.pin,
                "Intervention or notebook load missing")


def grade(benchmarks, kit, folder, pin):
    _, _, case = registered(benchmarks, kit)
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client
    serialize = partial(Client.serialize_request, None)
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))
    lamps = lru_cache(maxsize=64)(run_path(str(benchmarks / "independent-circuit/grade.py"))["lamps"])
    run = read(folder / "practice.json")
    details, = read(folder / "gga_run_details.json")["per_game_results"]
    require(run["notebook_sha256"] == pin and run["seed"] == case["seed"] and run["game_s"] == 30,
            "Wrong notebook, seed or game time")
    require(details["status"] == "ok" and details["render_stats"]["wall_capped_s"] is None and
            details["cadence_stats"]["replies"] == run["steps"] and
            all(details["cadence_stats"][k] == 0 for k in ("dropped", "refused", "replaced", "reloads", "relaunches")),
            "Invalid physical run")
    previous = None
    calls = Counter()
    hops = []
    pictures = {}
    prefix = {}
    late = None
    for turn, context, obs, _, _ in camera["camera_turns"](folder, run["steps"], serialize):
        frame = turn["frame"]
        require(obs["info"]["fps"] == 20 and obs["info"]["grid_frames"] == 4 and
                not {"game_id", "title", "genre"}.intersection(obs["info"]), "Wrong clock or game labels")
        action = (turn["tool"], turn["params"])
        require(action in (("skip", {}), ("press_key", HOP)), "Unexpected road input")
        calls[action[0]] += 1
        if action[0] == "press_key":
            hops.append(frame)
        if previous is None:
            require(frame == 4 and not obs["last_action"], "Wrong opening")
        else:
            sent, tool = previous
            receipt = obs["last_action"]
            require(receipt["tool"] == tool and receipt["ok"] is True and receipt["frame"] == frame and
                    sent <= receipt["run_frame"] <= receipt["received_frame"] < frame and
                    frame-4 <= receipt["received_frame"] and
                    not any(receipt.get(k) for k in ("error", "dropped", "replaced", "refused", "notice")),
                    "Receipt contradicts its request")
            if frame != sent+4:
                require(late is None and tool == "press_key" and sent == hops[0] and frame == sent+8,
                        "Extra or unexpected delayed request")
                require(obs["program"] and obs["held"]["keys"] == ["ArrowUp"], "Key was not active at delivery")
                late = dict(sent=sent, received=receipt["received_frame"], run=receipt["run_frame"],
                            effective=frame, latency_s=receipt["wall_latency_s"],
                            held=obs["held"], program=obs["program"])
        for seconds, data in (*obs["history"], *obs["frames"]):
            tick = round(seconds*20)
            key = sha256(data).hexdigest()
            points = lamps(data)
            if tick in pictures:
                require(pictures[tick] == (key, points), "Disagreeing frames")
            pictures[tick] = key, points
        previous = frame, action[0]
    require(late and late["latency_s"] >= DELAY_S and previous[0] == 596 and
            run["steps"] == 148 and hops[0] == 104, "Wrong game length or intended first delay")
    require(set(pictures) == set(range(1, 597)), "Incomplete visible camera history")
    events = []
    best = 0
    for tick in sorted(pictures):
        key, points = pictures[tick]
        if tick <= late["effective"]:
            prefix[tick] = key
        if points > best and tick > 1 and pictures[tick-1][1] == points:
            best = points
            events.append(dict(frame=tick, row=best, jpegs=[pictures[tick-1][0],key]))
    return dict(notebook=pin, game="Parcel Dash", seed=case["seed"], seconds=case["seconds"],
                browser=details["render_stats"]["browser"], decisions=run["steps"], pictures=len(pictures),
                calls=dict(calls), successful_hop_requests=hops, late_receipt=late, confirmed_rows=best,
                lamp_events=events), prefix


def report(args):
    sys.path.insert(0, str(args.benchmarks / "round-entry/one-key"))
    from evidence import Recordings
    pins = dict(parent=PARENT, candidate=args.pin)
    reader = Recordings(args.benchmarks)
    file = args.out / "live-pictures.tar.xz"
    card = args.out / "live.json"
    if args.command == "pack":
        argfiles = {role: args.inputs / role for role in ROLES}
        evidence = reader.pack(argfiles, file)
    else:
        evidence = read(card)["archive"]
    require(evidence["sha256"] == digest(file) and file.stat().st_size == evidence["bytes"] and
            evidence["roles"] == 2, "Wrong live archive")
    with TemporaryDirectory() as work:
        root = Path(work)
        require(reader.restore(file, ROLES, root) == evidence["pictures"], "Wrong restored picture count")
        data = {role: grade(args.benchmarks, args.kit, root / role, pins[role]) for role in ROLES}
        require(data["parent"][1] == data["candidate"][1] and
                data["parent"][0]["browser"] == data["candidate"][0]["browser"], "Opening pictures or browser differ")
        turns = {role: [json.loads(line) for line in (root / role / "turns.jsonl").read_bytes().splitlines()]
                 for role in ROLES}
        first_change = None
        for parent, candidate in zip(turns["parent"], turns["candidate"], strict=True):
            require(parent["frame"] == candidate["frame"], "Different decision clocks")
            if first_change is None and (parent["tool"], parent["params"]) != (candidate["tool"], candidate["params"]):
                first_change = parent["frame"]
        require(first_change is not None, "Both runs made identical moves")
        through = first_change + 4

        def opening(role):
            history = {}
            packets = read(root / role / "pictures.json")
            contexts = (root / role / "camera-requests.jsonl").read_bytes().splitlines()
            for packet, line in zip(packets, contexts, strict=True):
                for t, key in packet["recent"] + json.loads(line)["history"]:
                    tick = round(t * 20)
                    if tick <= through:
                        history[tick] = key
            require(set(history) == set(range(1, through + 1)), "Incomplete common opening")
            return history

        require(opening("parent") == opening("candidate"), "Pictures differ before changed command took effect")
    result = dict(registration=REGISTRATION, delay_seconds=DELAY_S, archive=evidence,
                  common_pictures=len(data["parent"][1]), first_different_request=first_change,
                  matched_through_first_different_delivery=through, players={role: data[role][0] for role in ROLES})
    if args.command == "pack":
        with card.open("x") as output:
            print(json.dumps(result, indent=2, allow_nan=False), file=output)
    require(result == read(card), "Live grade differs")
    for role, p in result["players"].items():
        print(role, p["late_receipt"], p["confirmed_rows"], p["successful_hop_requests"])


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise RuntimeError("Use python -I -B with assertions")
    cli = ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="command", required=True)
    fields = {"play": ("benchmarks", "kit", "source", "book", "out"),
              "pack": ("benchmarks", "kit", "inputs", "out"), "check": ("benchmarks", "kit", "out")}
    for name, paths in fields.items():
        sub = cmds.add_parser(name)
        for field in paths:
            sub.add_argument(field, type=lambda s: Path(s).resolve())
        sub.add_argument("pin", help="SHA-256 of the notebook played or the candidate being compared")
    args = cli.parse_args()
    play(args) if args.command == "play" else report(args)
