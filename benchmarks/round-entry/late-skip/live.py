"""Freeze, capture and regrade two installed COUNT players under one late skip each."""
from argparse import ArgumentParser
from collections import Counter
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
from statistics import median
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from time import sleep
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
study = run_path(str(HERE.parent / "still-questions/panel.py"))
arguments, digest, pinned, qualification, read, require, save, verify_files = (
    study[k] for k in ("arguments", "digest", "pinned", "qualification", "read", "require", "save", "verify_files")
)
REGISTRATION = "27ca9a9449327a944b21320f7176fe9f03ec34fcd2ebee254af675c8f30e9be4"
ROLES = ("parent", "candidate")
ISSUED, EFFECTIVE, DELAY_MS = 88, 96, 250
FRAMES = [f for f in range(4, 1200, 4) if f != ISSUED + 4]
ARCHIVE = "live-pictures.tar.xz"


def inputs(args):
    rounds = args.benchmarks / "round-entry"
    for path in (args.output, getattr(args, "scratch", args.output), getattr(args, "folder", args.output)):
        require(not path.is_relative_to(args.benchmarks) or path.is_relative_to(rounds / "late-skip"),
                "Earlier benchmark directory")
        require(not path.is_relative_to(args.cache) and not path.is_relative_to(args.kit), "Protected organizer data")
    previous, shared = rounds / "still-questions", rounds / "one-key"
    registered = pinned(previous / "registration.json", REGISTRATION)
    prior = pinned(previous / "freeze.json", registered["freeze"])
    case = dict(registered["games"]["count"], order=list(ROLES))
    require(case["seconds"] == 60 and case["seed"] == 3055224295, "Wrong COUNT registration")
    runtime = pinned(shared / "freeze.json", prior["practice_lock"])
    verify_files(args.benchmarks, {**prior["helpers"], **runtime["readers"]})
    verify_files(previous, prior["source"])
    verify_files(shared, runtime["scorer"])
    verify_files(args.cache, {"docs/count/main.js": case["source"], "bundle.js": runtime["bundle"],
                              **runtime["notices"]})
    sdk = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))["sdk"]
    require(sdk(args.kit) == runtime["sdk"] and digest(args.source / "practice_notebook.py") == runtime["practice"],
            "Changed kit or practice runner")
    sys.path.insert(0, str(shared))
    return case, prior, sdk


def freeze(args, case, prior):
    from regrade import Judge

    judge = Judge(args.benchmarks, args.kit, args.cache)
    players = {role: judge.identity(getattr(args, role)) for role in ROLES}
    parent, candidate = players.values()
    receipt = HERE / "checks/qualification.json"
    qualified = qualification(receipt)
    scripts = {f: digest(HERE / f) for f in ("build.py", "qualify.py", "late-skip.patch", "live.py")}
    commands = list(map(json.loads, receipt.with_name("commands.jsonl").read_bytes().splitlines()))
    builds = {row["check"]: row["script"] for row in commands}
    require(all(row["exit"] == 0 for row in commands)
            and builds["build-release"] == builds["build-copy"] == scripts["build.py"]
            and qualified["qualifier"] == scripts["qualify.py"] and qualified["patch"] == scripts["late-skip.patch"],
            "Qualification does not match this build")
    require(parent == prior["players"]["candidate"] and qualified["parent"] == parent["notebook"]
            and qualified["notebook"] == candidate["notebook"] and qualified["agent"] != parent["modules"]["agent.py"]
            and candidate["modules"] == {**parent["modules"], "agent.py": qualified["agent"]},
            "Expected revision 40 and its qualified successor")
    lock = dict(previous_registration=REGISTRATION, practice_lock=prior["practice_lock"],
                players=players, source=scripts, qualification=digest(receipt), case=case,
                delay=dict(tool="skip", issued_frame=ISSUED, sleep_ms=DELAY_MS, effective_frame=EFFECTIVE),
                fps=20, grid_frames=4, checkpoints=[30, 60], consecutive_score_frames=2, target_lead_at_60=1)
    return lock, judge


def record(args, case, sdk):
    """Run in a clean interpreter so the organizer imports the staged registry before loading the game."""
    import panel

    lock = pinned(args.output / "freeze.json", args.pin)
    book = getattr(args, args.role)
    require(lock["case"] == case and lock["source"]["live.py"] == digest(Path(__file__))
            and digest(book) == lock["players"][args.role]["notebook"], "Different recording inputs")
    with TemporaryDirectory() as work:
        kit = Path(work) / "kit"
        panel.stage(args.cache, args.kit, kit, case, sdk)
        sys.path[:0] = [str(args.source), str(kit)]
        os.environ.update(GGA_ROOT=str(kit), GGA_HEADLESS="1", GGA_GAMES="count", GGA_MINUTES="1")
        from gga.game import Game

        original = Game.handle_tool
        frame, delayed = None, False

        def observe(packet):
            nonlocal frame
            frame = packet["frame"]
            return packet

        def deliver(game, name, params, *rest, **options):
            nonlocal delayed
            if frame == ISSUED:
                require(not delayed and (name, params) == ("skip", {}), "Expected a single frame-88 skip")
                delayed = True
                sleep(DELAY_MS / 1000)
            return original(game, name, params, *rest, **options)

        runner = run_path(str(args.benchmarks / "unfamiliar-paddle/play.py"))["play"]
        with patch.object(Game, "handle_tool", deliver):
            runner(args.source, kit, book, args.folder, "count", 1, case["date"], case["salt"], camera_filter=observe)
        require(delayed, "The intended skip never reached the gateway")


def clock(folder, case, player):
    import polars as pl

    game = read(folder / "practice.json")
    result, = read(folder / "gga_run_details.json")["per_game_results"]
    grid, render, cadence = game["decision_grid"], result["render_stats"], result["cadence_stats"]
    require(game["game"] == result["game_id"] == case["game"] and game["seed"] == result["seed"] == case["seed"]
            and game["practice_date"] == case["date"] and game["practice_seed_salt"] == case["salt"]
            and game["notebook_sha256"] == player["notebook"] and game["source_sha256"] == player["modules"]["agent.py"],
            "Unexpected player or game")
    require(result["status"] == "ok" and render["headless"] and game["wall_capped_s"] is render["wall_capped_s"] is None
            and game["game_s"] == result["elapsed_s"] == render["game_s"] == 60 and game["last_observation_s"] == 59.8
            and result["picture_stats"]["drawn"] == 1200 and grid["last_frame"] == 1196
            and grid["first_frame"] == grid["grid_frames"] == 4
            and game["steps"] == result["steps"] == grid["observed_points"] == cadence["replies"] == len(FRAMES)
            and grid["unobserved_points"] == grid["unobserved_with_timed_reply"] == grid["gaps"] == 1
            and cadence["lag"] == {"1": 297, "2": 1}
            and game["missed_reply_clocks"] == dict(gaps=1, measured=1, unavailable=0, missed_observations=1),
            "Expected a full minute with exactly one missed decision")
    for source, fields in (
        (game, ("agent_errors", "refused", "dropped")),
        (result, ("action_errors", "dropped")),
        (result["picture_stats"], ("late",)),
        (render, ("input_timeouts", "hangs", "observer_failures", "reader_lost")),
        (cadence, ("refused", "replaced", "dropped", "behind", "reloads", "relaunches")),
    ):
        for key in fields:
            require(not source[key], "Organizer reported " + key)
    require(pl.read_parquet(folder / "submission.parquet").to_dicts() == [game["gateway_row"]]
            == [dict(game_id=case["game"], score=result["normalized_score"])], "Wrong gateway output")
    return game, result


def receipt(obs, previous, row, game):
    ack, frame = obs["last_action"], obs["frame"]
    if previous is None:
        require(not ack and not obs["program"], "Unexpected opening receipt")
        return
    require(ack["tool"] == previous["tool"] and ack["ok"] is True and ack["frame"] == frame
            and all(type(ack[k]) is int for k in ("frame", "received_frame", "run_frame"))
            and previous["frame"] <= ack["run_frame"] <= ack["received_frame"] < frame
            and frame - 4 <= ack["received_frame"]
            and not any(ack.get(k) for k in ("error", "refused", "dropped", "notice", "replaced")),
            f"Invalid delivery at frame {frame}")
    if frame == EFFECTIVE:
        gap, = game["decision_grid"]["gap_receipts"]
        clock = row["preceding_gap_clock"]
        event, intervals = clock["participant"], clock["intervals"]
        require(previous["frame"] == gap["issued_frame"] == ISSUED and gap["next_frame"] == frame
                and ack["tool"] == "skip" and ack["wall_latency_s"] >= DELAY_MS / 1000
                and clock["accounting"] == gap and clock["missed"] == 1
                and event["frame"] == ISSUED and event["ok"] is True
                and event["agent_wall_ns"] == intervals["agent_ns"]
                and abs(intervals["elapsed_ns"] / 1e6 - previous["relay_ms"]) < .001
                and all(gap[k] == ack[k] for k in ("received_frame", "run_frame", "wall_latency_s")),
                "Missing or inconsistent delayed skip")
        previous["agent_ms"] = intervals["agent_ns"] / 1e6
    previous.update(receipt=ack, keys_at_delivery=obs["held"]["keys"], program_at_delivery=obs["program"])


def measure(judge, folder, case, player):
    from counter import best
    from regrade import delivery

    game, result = clock(folder, case, player)
    replies, pictures, readings = {}, [], []
    previous = pressed = None
    wires, size = sha256(), 0
    stream = judge.camera(folder, len(FRAMES), judge.serialize)
    for frame, (row, context, obs, _, _) in zip(FRAMES, stream, strict=True):
        info = obs["info"]
        require(obs["frame"] == frame and obs["elapsed_s"] == frame / 20
                and info["remaining_s"] == round(60 - frame / 20, 1)
                and info["fps"] == row["fps"] == 20 and info["grid_frames"] == row["grid_frames"] == 4
                and [info["width"], info["height"]] == case["viewport"]
                and not {"title", "genre", "game_id", "game"}.intersection(info)
                and all(info[k] == case["registry"][k] for k in ("description", "controls")),
                f"Changed observation at frame {frame}")
        receipt(obs, previous, row, game)
        pressed = delivery(obs, previous, pressed)
        require(obs["frames"][-1][1] == obs["image"] and row["image_bytes"] == len(obs["image"])
                and len(obs["frames"]) == 4 and len(obs["history"]) == (4 if frame == EFFECTIVE else 0),
                f"Incomplete picture strip at frame {frame}")
        for seconds, jpeg in (*obs["history"], *obs["frames"]):
            require(seconds == (len(pictures) + 1) / 20, "Missing or reordered picture")
            pictures.append(sha256(jpeg).hexdigest())
            readings.append(judge.read_score(jpeg))
        name, params = row["tool"], row["params"]
        require(judge.validate(name, params, *case["viewport"]) == params and 0 <= row["relay_ms"] < 200
                and ((name, params) == ("skip", {}) or
                     (name == "press_key" and params["key"] == "Space" and not pressed)), "Unexpected reply")
        previous = replies[frame] = dict(frame=frame, seconds=row["seconds"], tool=name, params=params,
                                         relay_ms=row["relay_ms"], keys_at_request=obs["held"]["keys"],
                                         receipt=None, keys_at_delivery=None, program_at_delivery=None)
        size += row["image_bytes"]
        wires.update(bytes.fromhex(context["wire_sha256"]))
    calls = Counter(action["tool"] for action in replies.values())
    times = sorted(a["relay_ms"] for a in replies.values())
    require(len(pictures) == 1196 and game["frame_hashes"] == dict(frames=len(FRAMES), jpeg_bytes=size)
            and calls["skip"] == result["cadence_stats"]["skipped"], "Camera or action totals disagree")
    card = dict(notebook=player["notebook"], browser=result["render_stats"]["browser"],
                steps=len(replies), receipts=len(replies) - 1, calls=dict(calls), pictures=len(pictures),
                distinct=len(set(pictures)), ordered_requests=wires.hexdigest(),
                relay_ms=dict(median=median(times), p95=times[(95 * len(times) - 1) // 100], maximum=times[-1]),
                scores={str(s): best(readings[:s * 20 - 4]) for s in (30, 60)},
                presses=[a for a in replies.values() if a["tool"] == "press_key"],
                late_skip=replies[ISSUED], after_gap=replies[EFFECTIVE],
                evidence={name: digest(folder / name) for name in judge.board["FILES"]})
    return card, pictures, replies


def comparison(parent, candidate):
    left, before, old = parent
    right, after, new = candidate
    require(left["browser"] == right["browser"], "Changed browser")

    def physical(reply):
        return reply["tool"], reply["params"].get("hold_ms", 100)

    first = next((f for f in FRAMES if physical(old[f]) != physical(new[f])), None)
    through = len(before)
    if first is not None and old[first]["receipt"]:
        through = old[first]["receipt"]["frame"]
    require(before[:through] == after[:through], "Different pictures before the first different input took effect")
    changed = next((i for i, (a, b) in enumerate(zip(before, after, strict=True), 1) if a != b), None)
    return dict(first_difference=first, matched_pictures=through, first_different_picture=changed,
                parent=old.get(first), candidate=new.get(first))


def replay(args, role, folder, judge, player, card):
    """Send the exact archived wires through a fresh notebook's organizer endpoint."""
    sys.path.insert(0, str(args.source))
    participant = run_path(str(args.benchmarks / "unfamiliar-paddle/camera_replay.py"))["participant"]
    wires, actions = sha256(), sha256()
    with TemporaryDirectory() as tmp:
        installed = Path(tmp) / "notebook"
        with participant(args.source, args.kit, getattr(args, role), installed) as (client, identity):
            judge.installed(installed, player)
            stream = judge.camera(folder, card["steps"], client.serialize_request)
            for frame, (row, context, _, _, request) in zip(FRAMES, stream, strict=True):
                reply = client.send("predict", request)
                require(isinstance(reply, dict) and not (reply.get("meta") or {}).get("error")
                        and (reply["tool"], reply["params"]) == (row["tool"], row["params"]),
                        f"{role} replay differs at frame {frame}")
                actions.update(json.dumps([row["tool"], row["params"]], sort_keys=True).encode() + b"\n")
                wires.update(bytes.fromhex(context["wire_sha256"]))
    require(identity == card["notebook"] and wires.hexdigest() == card["ordered_requests"], "Changed replay inputs")
    return dict(matching=len(FRAMES), replies=actions.hexdigest(), ordered_requests=wires.hexdigest())


def report(args, lock, judge, reader, archive, invalid):
    path = args.output / ARCHIVE
    require(digest(path) == archive["sha256"] and path.stat().st_size == archive["bytes"] and archive["roles"] == 2,
            "Changed camera archive")
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        require(reader.restore(path, ROLES, root) == archive["pictures"], "Wrong JPEG count")
        results = {}
        for role, player in lock["players"].items():
            folder = root / role
            results[role] = measure(judge, folder, lock["case"], player)
            card = results[role][0]
            card["replay"] = replay(args, role, folder, judge, player, card)
    players = {r: results[r][0] for r in ROLES}
    delta = {s: players["candidate"]["scores"][s]["points"] - players["parent"]["scores"][s]["points"]
             for s in ("30", "60")}
    return dict(freeze=args.pin, game="count", seed=lock["case"]["seed"], order=list(ROLES), seconds=60,
                delay=lock["delay"], archive=archive, invalid=invalid, players=players,
                comparison=comparison(results["parent"], results["candidate"]), candidate_minus_parent=delta,
                target_met=delta["60"] >= lock["target_lead_at_60"])


def capture(args, lock, judge, reader):
    """Reuse the one-key attempt ledger. A retry can resume only a technically invalid minute."""
    import match

    def launch(options, case, book, folder, log):
        role = book.stem
        command = [sys.executable, "-I", "-B", __file__, "record", args.benchmarks, args.kit, args.source,
                   args.cache, args.parent, args.candidate, args.output, args.pin, role, folder]
        run(command, stdout=log, stderr=log, check=True)

    def grade(folder, case, role, player):
        return measure(judge, folder, case, player)

    args.scratch.mkdir(parents=True, exist_ok=True)
    with (args.output / "freeze.json").open("rb") as handle, TemporaryDirectory() as tmp:
        flock(handle, LOCK_EX | LOCK_NB)
        if (args.output / "live.json").exists():
            return check(args, lock, judge, reader)
        archive_path = args.output / ARCHIVE
        if archive_path.exists():
            require(all((args.scratch / "count" / role / "1.log").exists() for role in ROLES),
                    "Resume the packed recording with its original scratch directory")
        save(args.scratch / "inputs.json", dict(freeze=args.pin))
        args.books = Path(tmp)
        invalid, folders = [], {}
        with patch.object(match.panel, "play", launch), patch.object(judge, "measure", grade):
            for role in ROLES:
                (args.books / f"{role}.ipynb").symlink_to(getattr(args, role))
                folders[role], _ = match.play(args, judge, lock["case"], role, lock["players"][role], invalid)
        if archive_path.exists():
            archive = reader.pack(folders, Path(tmp) / ARCHIVE)
            require(digest(archive_path) == archive["sha256"], "Different previously packed recording")
        else:
            archive = reader.pack(folders, archive_path)
        result = report(args, lock, judge, reader, archive, invalid)
        save(args.output / "live.json", result)
        return result


def check(args, lock, judge, reader):
    saved = read(args.output / "live.json")
    result = report(args, lock, judge, reader, saved["archive"], saved["invalid"])
    require(saved == result, "Camera regrade or fresh notebook replay differs")
    return result


def main():
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    for mode in ("freeze", "capture", "check", "record"):
        sub = modes.add_parser(mode, allow_abbrev=False)
        arguments(sub)
        if mode != "freeze":
            sub.add_argument("pin", help="SHA-256 of freeze.json")
        if mode == "capture":
            sub.add_argument("scratch", type=lambda p: Path(p).resolve())
            sub.add_argument("--retry-invalid", action="store_true")
        if mode == "record":
            sub.add_argument("role", choices=ROLES)
            sub.add_argument("folder", type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    case, prior, sdk = inputs(args)
    if args.mode == "record":
        return record(args, case, sdk)
    lock, judge = freeze(args, case, prior)
    if args.mode == "freeze":
        print(save(args.output / "freeze.json", lock), "freeze.json")
        return
    require(pinned(args.output / "freeze.json", args.pin) == lock, "Different players or registered conditions")
    from evidence import Recordings

    operation = capture if args.mode == "capture" else check
    result = operation(args, lock, judge, Recordings(args.benchmarks))
    print(digest(args.output / "live.json"), result["candidate_minus_parent"], "target", result["target_met"])


if __name__ == "__main__":
    main()
