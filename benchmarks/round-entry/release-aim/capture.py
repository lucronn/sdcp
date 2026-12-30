"""Run one release-aim notebook in a fresh organizer process, delaying only the frame 12 reply."""
from argparse import ArgumentParser
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from time import sleep
from unittest.mock import patch


PARENT = "c0eba70f69e8e5c5ec85eb878c41c87b59e89444ae79cbfb94b5aa3c27860782"
REGISTRATION = "61ba7d5048d144a1ac08044d112c41fc90292f5a22d1654c3bacf572ae626c8e"
GAMES = ("mortar", "throwm")
DELAYS = (0, 250, 450, 650, 850)
ROLES = ("parent", "candidate")
ISSUED = 12
TAP = ("press_key", {"key": "Space", "hold_ms": 100})


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    data = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    with NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(data)
        tmp.flush()
        try:
            os.link(tmp.name, path)
        except FileExistsError:
            assert path.read_bytes() == data, path


def arguments(live=False):
    parser = ArgumentParser(description="Verify paired release-aim cameras." if live else __doc__)
    if live:
        parser.add_argument("mode", choices=("pack", "check", "summary"))
    for field in ("benchmarks", "kit", "source", "cache", "parent", "candidate"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    parser.add_argument("pin")
    parser.add_argument("episodes", type=lambda p: Path(p).resolve())
    parser.add_argument("game", choices=GAMES, nargs="?" if live else None)
    parser.add_argument("delay", choices=DELAYS, type=int, nargs="?" if live else None)
    if not live:
        parser.add_argument("role", choices=ROLES)
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    if live and ((args.game is None) != (args.delay is None) or (args.mode == "summary" and args.game)):
        parser.error("Provide both game and delay for one pair, or neither for the full panel")
    assert digest(args.parent) == PARENT and digest(args.candidate) == args.pin
    args.rounds = args.benchmarks / "round-entry"
    plan = args.rounds / "paired-controls/transfer/registration.json"
    assert digest(plan) == REGISTRATION
    args.cases = read(plan)["games"]
    return args


def order(game, delay):
    reverse = (GAMES.index(game) + DELAYS.index(delay)) % 2
    return list(reversed(ROLES)) if reverse else list(ROLES)


def timeline(delay):
    returned = ISSUED + 4 * (1 + delay // 200)
    return [t for t in range(4, 1200, 4) if not ISSUED < t < returned]


def record(args, folder):
    """Stage the pinned case. Sleeping at handoff preserves the participant's original reply and clock."""
    sys.path.insert(0, str(args.rounds / "one-key"))
    import panel

    case = args.cases[args.game]
    assert case["seconds"] == 60 and case["game"] == args.game
    circuit = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))
    with TemporaryDirectory() as tmp:
        kit = Path(tmp) / "kit"
        panel.stage(args.cache, args.kit, kit, case, circuit["sdk"])
        sys.path[:0] = [str(args.source), str(kit)]
        os.environ.update(GGA_HEADLESS="1", GGA_ROOT=str(kit), GGA_GAMES=args.game, GGA_MINUTES="1.0")
        from gga.game import Game

        original = Game.handle_tool
        tick, seen = None, False

        def observe(packet):
            nonlocal tick
            tick = packet["frame"]
            return packet

        def deliver(game, name, params, *rest, **options):
            nonlocal seen
            if tick == ISSUED:
                assert not seen and (name, params) == TAP
                seen = True
                if args.delay:
                    sleep(args.delay / 1000)
            return original(game, name, params, *rest, **options)

        runner = run_path(str(args.benchmarks / circuit["RECORDER"]))["play"]
        with patch.object(Game, "handle_tool", deliver):
            runner(args.source, kit, getattr(args, args.role), folder, args.game, 1.0,
                   case["date"], case["salt"], camera_filter=observe)
        assert seen


def inspect(folder, delay):
    """Catch the wrong delivery grid before starting another arm. The archive verifier regrades every packet."""
    run = read(folder / "practice.json")
    details, = read(folder / "gga_run_details.json")["per_game_results"]
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    ticks = timeline(delay)
    assert run["steps"] == len(ticks) and [t["frame"] for t in turns] == ticks
    assert details["status"] == "ok" and not any(run[k] for k in ("refused", "agent_errors", "dropped"))
    assert not any(details["cadence_stats"][k] for k in ("refused", "replaced", "dropped", "reloads", "relaunches"))
    assert all(t["previous"]["ok"] and t["previous"]["frame"] == t["frame"] for t in turns[1:])
    assert (turns[2]["tool"], turns[2]["params"]) == TAP
    receipt = turns[3]["previous"]
    assert receipt["ok"] and receipt["tool"] == "press_key" and receipt["frame"] == ticks[3]
    assert delay <= receipt["wall_latency_s"] * 1000 < (ticks[3] - ISSUED) * 50
    return dict(steps=run["steps"], first_shot=receipt, notebook=run["notebook_sha256"])


def capture(args):
    scratch = args.episodes / "scratch" / args.game / str(args.delay)
    role = scratch / args.role
    role.mkdir(parents=True, exist_ok=True)
    with (scratch / "capture.lock").open("a") as handle:
        flock(handle, LOCK_EX | LOCK_NB)
        roles = order(args.game, args.delay)
        save(scratch / "inputs.json", dict(game=args.game, delay_ms=args.delay, order=roles,
                                          parent=PARENT, candidate=args.pin, registration=REGISTRATION))
        if args.role == roles[1]:
            assert (scratch / roles[0] / "valid.json").is_file(), "Run the first registered arm first"
        valid = role / "valid.json"
        if valid.exists():
            return read(valid)
        attempt = 1
        while (role / f"{attempt}.failed.json").exists():
            attempt += 1
        folder = role / str(attempt)
        try:
            if not folder.exists():
                record(args, folder)
            result = inspect(folder, args.delay)
            assert result["notebook"] == digest(getattr(args, args.role))
        except BaseException as exc:
            files = ("practice.json", "gga_run_details.json", "turns.jsonl", "pictures.json", "camera-requests.jsonl")
            evidence = {k: digest(folder / k) for k in files if (folder / k).is_file()}
            failure = dict(attempt=attempt, role=args.role, error=type(exc).__name__, evidence=evidence)
            if "practice.json" in evidence:
                run = read(folder / "practice.json")
                fields = ("steps", "refused", "agent_errors", "dropped", "missed_reply_clocks", "decision_grid")
                failure["clock"] = {key: run.get(key) for key in fields}
            save(role / f"{attempt}.failed.json", failure)
            raise
        save(valid, dict(attempt=attempt, **result))
        return read(valid)


if __name__ == "__main__":
    print(json.dumps(capture(arguments()), indent=2, allow_nan=False))
