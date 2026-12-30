"""Record one JUJUMP arm with ordinary timing or one late reply at frame 44."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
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


GAME = "jujump"
PARENT = "a39fb69b3b03564b8a7904dbcfefa98b1063be13a95d2f6f74a63de042e98dd5"
REGISTRATION = "7554a7e66a29661e66c38091b63be861186cea79a2b58d1ceecda9dd6dd7959d"
PRIOR = "1be6be3f005bf0485167271ed2fc002f47d0061f400fdc51665fd46de7766210"
DELAYS = (0, 250, 450, 650, 850)
ROLES = ("parent", "candidate")
ISSUED = 44
HELPERS = {
    "named-controls/live.py": "a4d78d9749847df01661f06146ec08c50109078e141f11134ac3a6d8a1edfedb",
    "named-controls/capture.py": "0cea92265f640ee07d82d1a3ca65fc92020f5260a2b8d8e63719a8ee9390e738",
    "named-controls/panel.py": "90db8a03ffe0a79650eaab2c3693d03e927b94149ecdb4c05a7e074b2443a72e",
    "release-aim/live.py": "e77174fd9f5751b9d38175e45e77f2f8f15251cf609ecf7d998b3379c26aa190",
    "release-aim/capture.py": "34d8034a9223c2549c2ff567a148976278fb4a3e8b4558746c920219ca6a37ca",
    "sampled-history/sampling.py": "6b54c4050661c6a068ed9a9ac0c2eb965f2c2e7db28d75779faf43344ba5fe5d",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path, pin=None):
    data = path.read_bytes()
    if pin is not None:
        assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def case(benchmarks, delay=0):
    plan = read(benchmarks / "round-entry/named-controls/registration.json", REGISTRATION)
    original = plan["games"][GAME]
    assert original["seconds"] == 600 and delay in DELAYS
    return dict(original, seconds=60 if delay else 600)


def camera(benchmarks, episodes, delay, role):
    if delay == 0 and role == "parent":
        return benchmarks / "round-entry/named-controls/episodes/jujump/candidate.tar.xz", ["candidate"]
    return episodes / str(delay) / (role + ".tar.xz"), [role]


def delivery_frame(delay):
    return ISSUED + 4 * (1 + delay // 200)


def ticks(delay):
    stop = 1200 if delay else 12000
    returned = delivery_frame(delay)
    return [frame for frame in range(4, stop, 4) if not ISSUED < frame < returned]


def inputs(args, delay, role):
    item = case(args.benchmarks, delay)
    return dict(game=GAME, seed=item["seed"], registration=REGISTRATION, seconds=item["seconds"],
                delay_ms=delay, role=role, notebook=args.pins[role], issued=ISSUED, delivery=delivery_frame(delay))


def setup(args):
    rounds = args.benchmarks / "round-entry"
    for name, pin in HELPERS.items():
        assert digest(rounds / name) == pin, name
    previous = run_path(str(rounds / "named-controls/live.py"))
    args.tools = previous["helpers"](args)
    args.save = previous["save"]
    args.failure = previous["capture"]["failure"]
    args.sample = run_path(str(rounds / "sampled-history/sampling.py"))["sample"]
    short = run_path(str(rounds / "release-aim/live.py"))
    args.clock, args.compare = short["clock"], short["comparison"]
    plan = read(rounds / "named-controls/registration.json", REGISTRATION)
    lock = read(rounds / "named-controls/freeze.json", plan["freeze"])
    shared = rounds / "one-key"
    runtime = read(shared / "freeze.json", lock["practice_lock"])
    for root, pins in ((args.benchmarks, runtime["readers"]), (shared, runtime["scorer"])):
        for name, pin in pins.items():
            assert digest(root / name) == pin, name
    args.circuit = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))
    assert args.circuit["sdk"](args.kit) == runtime["sdk"]
    assert digest(args.source / "practice_notebook.py") == runtime["practice"]
    sys.path.insert(0, str(shared))
    import panel
    assert Path(panel.__file__).resolve() == shared / "panel.py"
    assert sha256(panel.PAGE.encode()).hexdigest() == runtime["page"]
    args.panel = panel
    args.books = dict(parent=args.book47, candidate=args.book48)
    args.pins = dict(parent=PARENT, candidate=args.pin48)
    assert {role: digest(book) for role, book in args.books.items()} == args.pins
    args.parent = lock["players"]["candidate"]
    assert args.parent["notebook"] == PARENT and args.pin48 != PARENT


def load_judge(args):
    # The judge imports gga.protocol. The recorder must import gga from the staged kit first.
    from regrade import Judge

    args.judge = Judge(args.benchmarks, args.kit, args.cache)
    args.players = {role: args.judge.identity(book) for role, book in args.books.items()}
    assert args.players["parent"] == args.parent
    assert {role: p["notebook"] for role, p in args.players.items()} == args.pins
    before, after = (args.players[role]["modules"] for role in ROLES)
    assert before != after and after == {**before, "agent.py": after["agent.py"]}


def arguments(live=False):
    parser = ArgumentParser(description="Regrade and replay JUJUMP." if live else __doc__)
    if live:
        parser.add_argument("mode", choices=("pack", "check", "summary"))
    for key in ("benchmarks", "kit", "source", "cache", "book47", "book48"):
        parser.add_argument(key, type=lambda p: Path(p).resolve())
    parser.add_argument("pin48")
    parser.add_argument("out", type=lambda p: Path(p).resolve())
    parser.add_argument("delay", type=int, choices=DELAYS, nargs="?" if live else None)
    parser.add_argument("role", choices=ROLES, nargs="?" if live else None)
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    if live and ((args.delay is None) != (args.role is None) or (args.mode == "summary" and args.role)):
        parser.error("Provide both delay and role for one arm, or neither for the full panel")
    if not live and args.delay == 0 and args.role == "parent":
        parser.error("Use live.py pack with 0 parent to restore and replay the registered camera")
    setup(args)
    if live:
        load_judge(args)
    return args


def record(args, folder, log):
    item, book = case(args.benchmarks, args.delay), args.books[args.role]
    if not args.delay:
        args.panel.play(args, item, book, folder, log)
        return
    with TemporaryDirectory() as tmp, redirect_stdout(log), redirect_stderr(log):
        kit = Path(tmp) / "kit"
        args.panel.stage(args.cache, args.kit, kit, item, args.circuit["sdk"])
        sys.path[:0] = [str(args.source), str(kit)]
        os.environ.update(GGA_HEADLESS="1", GGA_ROOT=str(kit), GGA_GAMES=GAME, GGA_MINUTES="1.0")
        from gga.game import Game
        from gga.spec import REPO

        assert REPO == kit.resolve()
        original = Game.handle_tool
        tick, seen = None, False

        def observe(packet):
            nonlocal tick
            tick = packet["frame"]
            return packet

        def handoff(game, name, params, *rest, **options):
            nonlocal seen
            if tick == ISSUED:
                assert not seen and name in ("press_key", "skip")
                seen = True
                sleep(args.delay / 1000)
            return original(game, name, params, *rest, **options)

        runner = run_path(str(args.benchmarks / args.circuit["RECORDER"]))["play"]
        with patch.object(Game, "handle_tool", handoff):
            runner(args.source, kit, book, folder, GAME, 1.0, item["date"], item["salt"], camera_filter=observe)
        assert seen


def check_gap(run, receipt, previous, delay):
    returned = delivery_frame(delay)
    gap, = run["decision_grid"]["gap_receipts"]
    assert gap["issued_frame"] == previous["frame"] == ISSUED and gap["next_frame"] == returned
    assert all(gap[key] == receipt[key] for key in ("run_frame", "received_frame", "wall_latency_s"))
    assert receipt["tool"] == previous["tool"] and receipt["ok"] is True and receipt["frame"] == returned
    assert ISSUED <= receipt["run_frame"] <= receipt["received_frame"] < returned
    assert receipt["received_frame"] >= returned - 4
    assert delay <= receipt["wall_latency_s"] * 1000 < (returned - ISSUED) * 50
    assert not any(receipt.get(k) for k in ("error", "refused", "dropped", "notice", "replaced"))


def delayed(args, folder, item, player, delay):
    """Reconstruct the sparse camera by timestamp. Gaps break score adjacency."""
    from counter import best
    from regrade import delivery

    frames = ticks(delay)
    run, official = args.clock(folder, item, player, frames)
    returned = delivery_frame(delay)
    earlier = [(t, t / 20, None) for t in range(ISSUED + 1, returned - 3)]
    history = [t for t, _ in args.sample(earlier, ISSUED, returned, True)]
    readings = [(None, None)] * frames[-1]
    wires, pictures, times, calls = sha256(), {}, [], Counter()
    previous = active = None
    size = 0
    judge = args.judge
    stream = judge.camera(folder, len(frames), judge.serialize)
    for tick, (row, wire, obs, _, _) in zip(frames, stream, strict=True):
        info = obs["info"]
        assert tick == row["frame"] == obs["frame"] and obs["elapsed_s"] == tick / 20
        assert info["remaining_s"] == round(60 - tick / 20, 1)
        assert info["fps"] == row["fps"] == 20 and info["grid_frames"] == row["grid_frames"] == 4
        assert [info["width"], info["height"]] == item["viewport"]
        assert not {"genre", "title", "game", "game_id"}.intersection(info)
        assert all(info[key] == item["registry"][key] for key in ("description", "controls"))
        assert [t for t, _ in obs["frames"]] == [t / 20 for t in range(tick - 3, tick + 1)]
        assert [t for t, _ in obs["history"]] == (history if tick == returned else [])
        assert obs["image"] == obs["frames"][-1][1] and row["image_bytes"] == len(obs["image"])
        assert 0 <= row["relay_ms"] < 200
        times.append(row["relay_ms"])
        size += len(obs["image"])
        if tick == returned:
            check_gap(run, obs["last_action"], previous, delay)
        else:
            judge.receipt(obs, previous)
        active = delivery(obs, previous, active)
        tool, params = row["tool"], row["params"]
        assert judge.validate(tool, params, *item["viewport"]) == params
        assert tool == "skip" or (tool == "press_key" and params["key"] == "Space" and active is None)
        calls[tool] += 1
        for seconds, image in (*obs["history"], *obs["frames"]):
            f = round(seconds * 20)
            assert f not in pictures
            pictures[f] = sha256(image).hexdigest()
            readings[f - 1] = judge.read_score(image)
        wires.update(bytes.fromhex(wire["wire_sha256"]))
        previous = row
    assert run["frame_hashes"] == dict(frames=len(frames), jpeg_bytes=size)
    assert calls["skip"] == official["cadence_stats"]["skipped"]
    missing = sorted(set(range(1, frames[-1] + 1)) - pictures.keys())
    assert len(pictures) == 4 * len(frames) + len(history)
    scores = {}
    for seconds in (30, 60):
        score = best(readings[:seconds * 20 - 4])
        score["unread"] -= len(missing)
        scores[str(seconds)] = score
    return dict(notebook=player["notebook"], agent=player["modules"]["agent.py"], seed=item["seed"],
                browser=official["render_stats"]["browser"], steps=len(frames), receipts=len(frames) - 1,
                pictures=len(pictures), distinct=len(set(pictures.values())), history=[round(t * 20) for t in history],
                missing=missing, calls=dict(calls), scores=scores, ordered_requests=wires.hexdigest(),
                relay_ms=dict(maximum=max(times), p95=sorted(times)[(95 * len(times) - 1) // 100]),
                evidence={name: digest(folder / name) for name in judge.board["FILES"]}), pictures


def measure(args, folder, delay, role):
    from counter import best

    player, item = args.players[role], case(args.benchmarks, delay)
    if delay:
        card, pictures = delayed(args, folder, item, player, delay)
    else:
        card, views, _ = args.judge.measure(folder, item, role, player)
        assert all(not json.loads(line)["history"] for line in (folder / "camera-requests.jsonl").read_bytes().splitlines())
        readings = [args.judge.read_score((folder / "pictures" / (key + ".jpg")).read_bytes()) for key in views[:1196]]
        card["scores"]["60"] = best(readings)
        pictures = dict(enumerate(views, 1))
        if role == "parent":
            original = read(args.benchmarks / "round-entry/named-controls/episodes/jujump/candidate.json", PRIOR)
            assert original["recorded"] == card and card["scores"]["600"]["points"] == 441
    for score in card["scores"].values():
        tick = score["frame"]
        score.update(confirmed_s=tick / 20, jpegs=[pictures[tick - 1], pictures[tick]])
    turns = (folder / "turns.jsonl").read_bytes().splitlines()
    issued, observed = map(json.loads, turns[ISSUED // 4 - 1:ISSUED // 4 + 1])
    assert issued["frame"] == ISSUED and observed["frame"] == delivery_frame(delay)
    card["at_handoff"] = dict(action=[issued["tool"], issued["params"]], receipt=observed["previous"])
    return card


def capture(args):
    root = args.out / "scratch" / str(args.delay) / args.role
    root.mkdir(parents=True, exist_ok=True)
    with (root / "capture.lock").open("a") as lock:
        flock(lock, LOCK_EX | LOCK_NB)
        args.save(root / "inputs.json", inputs(args, args.delay, args.role))
        valid = root / "valid.json"
        if valid.exists():
            return read(valid)
        attempt = 1
        while (root / f"{attempt}.failed.json").exists():
            attempt += 1
        folder = root / str(attempt)
        log = folder.with_suffix(".log")
        try:
            try:
                if not (folder.exists() or log.exists()):
                    with log.open("x") as output:
                        record(args, folder, output)
            finally:
                load_judge(args)
            args.judge.installed(folder / "notebook", args.players[args.role])
            card = measure(args, folder, args.delay, args.role)
        except Exception as exc:
            failure = args.failure(folder, attempt, args.role, type(exc).__name__, args.judge)
            args.save(root / f"{attempt}.failed.json", failure)
            raise
        result = dict(attempt=attempt, recorded=card)
        args.save(valid, result)
        return result


if __name__ == "__main__":
    print(json.dumps(capture(arguments()), indent=2, allow_nan=False))
