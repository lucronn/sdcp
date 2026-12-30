"""Record one registered flight-time arm. Each invocation owns one browser and one notebook."""
from argparse import ArgumentParser
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import sleep
from unittest.mock import patch


PANEL = "09f273bf05be4dc4c7f54fc37e62f9e91a768d011deebd632ebcb6c4d6c98a6e"
LONG = "65a5c2125aa23489a8d0d505a3687c17b58cff407c7e9429c1eebcc490611b91"
ROLES = ("r44", "r45", "r46")
OLD = {"r44": "parent", "r45": "candidate"}
GAMES = ("mortar", "throwm")
DELAYS = (0, 250, 450, 650, 850)
LATE = 1050


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path, pin=None):
    data = path.read_bytes()
    if pin:
        assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def arguments(mode="capture"):
    parser = ArgumentParser(description=__doc__ if mode == "capture" else "Verify the frozen flight-time panel.")
    if mode != "capture":
        parser.add_argument("mode", choices=("pack", "check", "summary"))
    for key in ("benchmarks", "kit", "source", "cache", *ROLES):
        parser.add_argument(key, type=lambda p: Path(p).resolve())
    parser.add_argument("pin")
    parser.add_argument("output", type=lambda p: Path(p).resolve())
    if mode == "capture":
        parser.add_argument("seconds", type=int, choices=(60, 600))
        parser.add_argument("delay", type=int, choices=(*DELAYS, LATE))
        parser.add_argument("role", choices=ROLES)
    else:
        if mode == "long":
            parser.add_argument("prior", type=lambda p: Path(p).resolve())
            parser.add_argument("--fresh-prior", action="store_true",
                                help="Use locally regenerated release-aim reports and cameras under PRIOR")
        parser.add_argument("game", choices=GAMES, nargs="?")
        parser.add_argument("delay", type=int, nargs="?", choices=(0, LATE) if mode == "long" else DELAYS)
        if mode == "long":
            parser.add_argument("role", choices=ROLES, nargs="?")
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    if mode == "capture":
        args.game = "mortar"
        if not new_camera(args.game, args.seconds, args.delay, args.role):
            parser.error("Only fresh MORTAR arms are registered for capture")
    else:
        selection = [args.game, args.delay] + ([args.role] if mode == "long" else [])
        if any(v is not None for v in selection) and (None in selection or args.mode == "summary"):
            parser.error("Specify a complete arm or omit the selection for the panel")
        if args.game == "throwm" and args.delay == LATE:
            parser.error("The long delay applies to MORTAR")
    args.rounds = args.benchmarks / "round-entry"
    args.study = args.rounds / "release-aim"
    capture = args.study / "capture.py"
    assert digest(capture) == "34d8034a9223c2549c2ff567a148976278fb4a3e8b4558746c920219ca6a37ca"
    args.base = run_path(str(capture))
    args.panel = read(args.study / "episodes/summary.json", PANEL)
    assert args.panel["registration"] == args.base["REGISTRATION"]
    args.cases = read(args.rounds / "paired-controls/transfer/registration.json", args.panel["registration"])["games"]
    args.pins = {role: args.panel["players"][actor] for role, actor in OLD.items()}
    assert args.pin not in args.pins.values()
    args.pins["r46"] = args.pin
    for role in ROLES:
        assert digest(getattr(args, role)) == args.pins[role], role
    return args


def new_camera(game, seconds, delay, role):
    if game != "mortar":
        return False
    if seconds == 60:
        return delay in DELAYS and role == "r46"
    return seconds == 600 and (delay == LATE or (delay == 0 and role == "r46"))


def ticks(seconds, delay):
    returned = 16 + 4 * (delay // 200)
    return [t for t in range(4, seconds * 20, 4) if not 12 < t < returned]


def record_long(args, folder):
    sys.path.insert(0, str(args.rounds / "one-key"))
    import panel

    case = dict(args.cases[args.game], seconds=600)
    notebook = getattr(args, args.role)
    if not args.delay:
        with folder.with_suffix(".log").open("x") as log:
            panel.play(args, case, notebook, folder, log)
        return
    # Same observer and handoff as release-aim/capture.py, with a ten-minute game clock.
    circuit = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))
    with TemporaryDirectory() as tmp:
        kit = Path(tmp) / "kit"
        panel.stage(args.cache, args.kit, kit, case, circuit["sdk"])
        sys.path[:0] = [str(args.source), str(kit)]
        os.environ.update(GGA_HEADLESS="1", GGA_ROOT=str(kit), GGA_GAMES=args.game, GGA_MINUTES="10.0")
        from gga.game import Game

        original = Game.handle_tool
        tick, seen = None, False

        def observe(packet):
            nonlocal tick
            tick = packet["frame"]
            return packet

        def deliver(game, name, params, *rest, **options):
            nonlocal seen
            if tick == args.base["ISSUED"]:
                assert not seen and (name, params) == args.base["TAP"]
                seen = True
                sleep(args.delay / 1000)
            return original(game, name, params, *rest, **options)

        runner = run_path(str(args.benchmarks / circuit["RECORDER"]))["play"]
        with patch.object(Game, "handle_tool", deliver):
            runner(args.source, kit, notebook, folder, args.game, 10.0, case["date"], case["salt"],
                   camera_filter=observe)
        assert seen


def inspect(args, folder, seconds, delay):
    if seconds == 60:
        return args.base["inspect"](folder, delay)
    run = read(folder / "practice.json")
    details, = read(folder / "gga_run_details.json")["per_game_results"]
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    frames = ticks(seconds, delay)
    assert run["steps"] == len(frames) and [v["frame"] for v in turns] == frames
    assert details["status"] == "ok" and not any(run[k] for k in ("refused", "agent_errors", "dropped"))
    assert not any(details["cadence_stats"][k] for k in ("refused", "replaced", "dropped", "reloads", "relaunches"))
    assert all(v["previous"]["ok"] and v["previous"]["frame"] == v["frame"] for v in turns[1:])
    assert (turns[2]["tool"], turns[2]["params"]) == args.base["TAP"]
    receipt = turns[3]["previous"]
    assert receipt["tool"] == "press_key" and delay <= receipt["wall_latency_s"] * 1000 < (frames[3] - 12) * 50
    return dict(steps=len(turns), first_shot=receipt, notebook=run["notebook_sha256"])


def inputs(args, seconds, delay, role):
    return dict(game="mortar", seconds=seconds, delay_ms=delay, role=role, players=args.pins, panel=PANEL)


def capture(args):
    root = args.output / "scratch" / str(args.seconds) / str(args.delay) / args.role
    root.mkdir(parents=True, exist_ok=True)
    save = args.base["save"]
    with (root / "capture.lock").open("a") as handle:
        flock(handle, LOCK_EX | LOCK_NB)
        save(root / "inputs.json", inputs(args, args.seconds, args.delay, args.role))
        valid = root / "valid.json"
        if valid.exists():
            return read(valid)
        attempt = 1
        while (root / f"{attempt}.failed.json").exists():
            attempt += 1
        folder = root / str(attempt)
        try:
            if not folder.exists():
                if args.seconds == 60:
                    args.base["record"](args, folder)
                else:
                    record_long(args, folder)
            result = inspect(args, folder, args.seconds, args.delay)
            assert result["notebook"] == args.pins[args.role]
        except BaseException as exc:
            files = ("practice.json", "gga_run_details.json", "turns.jsonl", "pictures.json", "camera-requests.jsonl")
            evidence = {k: digest(folder / k) for k in files if (folder / k).is_file()}
            failure = dict(attempt=attempt, role=args.role, error=type(exc).__name__, evidence=evidence)
            if "practice.json" in evidence:
                run = read(folder / "practice.json")
                fields = ("steps", "refused", "agent_errors", "dropped", "missed_reply_clocks", "decision_grid")
                failure["clock"] = {k: run.get(k) for k in fields}
            save(root / f"{attempt}.failed.json", failure)
            raise
        save(valid, dict(attempt=attempt, **result))
        return read(valid)


if __name__ == "__main__":
    print(json.dumps(capture(arguments()), indent=2, allow_nan=False))
