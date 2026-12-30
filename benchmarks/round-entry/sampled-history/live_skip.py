"""Delay one skip in two fresh COUNT openings, then verify both cameras and server replies."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import sleep
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
DURATION = run_path(str(HERE / "duration.py"))
SAMPLE = run_path(str(HERE / "sampling.py"))["sample"]
ROLES = ("parent", "candidate")
ISSUED = 56
RETURNED = 92
WAIT_MS = 1650
SECONDS = 12
FRAMES = [t for t in range(4, SECONDS * 20, 4) if not ISSUED < t < RETURNED]


def read(path):
    return json.loads(path.read_bytes())


def configuration(args):
    previous = args.benchmarks / "round-entry/visual-cues"
    helpers = run_path(str(previous / "live.py"))
    summary = helpers["pinned"](previous / "episodes/summary.json", DURATION["SUMMARY"])
    plan = helpers["pinned"](previous / "registration.json", summary["registration"])
    args.notebook = args.candidate
    return dict(plan["games"]["count"], seconds=SECONDS), summary["players"]["candidate"]


def record(args, case, parent_pin):
    rounds = args.benchmarks / "round-entry"
    sys.path.insert(0, str(rounds / "one-key"))
    import panel

    book = getattr(args, args.role)
    assert panel.digest(book) == (parent_pin if args.role == "parent" else args.pin)
    folder = args.folder / args.role
    assert not folder.exists()
    circuit = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))
    with TemporaryDirectory() as tmp:
        kit = Path(tmp) / "kit"
        panel.stage(args.cache, args.kit, kit, case, circuit["sdk"])
        sys.path[:0] = [str(args.source), str(kit)]
        os.environ.update(GGA_HEADLESS="1", GGA_ROOT=str(kit), GGA_GAMES="count", GGA_MINUTES=str(SECONDS / 60))
        from gga.game import Game

        original = Game.handle_tool
        tick, delayed = None, False

        def observe(packet):
            nonlocal tick
            tick = packet["frame"]
            return packet

        def deliver(game, name, params, *rest, **options):
            nonlocal delayed
            if tick == ISSUED:
                assert not delayed and (name, params) == ("skip", {})
                delayed = True
                sleep(WAIT_MS / 1000)
            return original(game, name, params, *rest, **options)

        runner = run_path(str(args.benchmarks / "unfamiliar-paddle/play.py"))["play"]
        with patch.object(Game, "handle_tool", deliver):
            runner(args.source, kit, book, folder, case["game"], SECONDS / 60,
                   case["date"], case["salt"], camera_filter=observe)
        assert delayed


def grade(folder, player, case, judge):
    from regrade import delivery

    run = read(folder / "practice.json")
    details, = read(folder / "gga_run_details.json")["per_game_results"]
    assert details["status"] == "ok" and run["game_s"] == details["elapsed_s"] == SECONDS
    assert run["seed"] == details["seed"] == case["seed"] and run["game"] == case["game"]
    assert run["notebook_sha256"] == player["notebook"] and run["source_sha256"] == player["modules"]["agent.py"]
    assert run["steps"] == len(FRAMES) and run["decision_grid"]["unobserved_points"] == 8
    assert not any(run[k] for k in ("agent_errors", "refused", "dropped", "wall_capped_s"))
    assert not any(details["cadence_stats"][k] for k in ("reloads", "relaunches", "dropped", "refused", "replaced"))
    assert details["picture_stats"]["drawn"] == SECONDS * 20 and not details["picture_stats"]["late"]
    stream = judge.camera(folder, run["steps"], judge.serialize)
    previous = pressed = None
    frames, requests, score, presses = {}, sha256(), [], []
    history = SAMPLE([(t, t / 20, None) for t in range(ISSUED + 1, RETURNED - 3)], ISSUED, RETURNED, True)
    for tick, (row, wire, obs, _, _) in zip(FRAMES, stream, strict=True):
        info = obs["info"]
        assert tick == row["frame"] == obs["frame"] and obs["elapsed_s"] == tick / 20
        assert info["remaining_s"] == round(SECONDS - tick / 20, 2)
        assert info["fps"] == 20 and info["grid_frames"] == 4
        assert not {"genre", "title", "game", "game_id"}.intersection(info)
        assert all(info[k] == case["registry"][k] for k in ("description", "controls"))
        assert [t for t, _ in obs["frames"]] == [t / 20 for t in range(tick - 3, tick + 1)]
        assert [t for t, _ in obs["history"]] == ([t for t, _ in history] if tick == RETURNED else [])
        assert obs["image"] == obs["frames"][-1][1]
        receipt = obs["last_action"]
        if previous:
            assert receipt["tool"] == previous["tool"] and receipt["ok"] and receipt["frame"] == tick
            assert previous["frame"] <= receipt["run_frame"] <= receipt["received_frame"] < tick
            assert tick - 4 <= receipt["received_frame"]
            assert not any(receipt.get(k) for k in ("refused", "replaced", "error", "dropped", "notice"))
        else:
            assert not receipt
        if tick == RETURNED:
            assert previous["frame"] == ISSUED and previous["tool"] == "skip"
            assert receipt["wall_latency_s"] >= WAIT_MS / 1000
            delayed = receipt
        pressed = delivery(obs, previous, pressed)
        action = row["tool"], row["params"]
        assert action in (("skip", {}), ("press_key", {"key": "Space", "hold_ms": 100}))
        if action[0] == "press_key":
            presses.append(tick)
        for t, image in (*obs["history"], *obs["frames"]):
            frame = round(t * 20)
            frames[frame] = sha256(image).hexdigest()
            points, _ = judge.read_score(image)
            if points is not None:
                score.append((frame, points))
        requests.update(bytes.fromhex(wire["wire_sha256"]))
        previous = row
    # Require consecutive actual frame numbers even when some JPEGs were discarded.
    confirmed = [(right, b) for (left, a), (right, b) in zip(score, score[1:]) if right == left + 1 and a == b]
    assert confirmed[0][1] == 0 and len(frames) == 4 * len(FRAMES) + 8
    peak = max(points for _, points in confirmed)
    at = next(t for t, points in confirmed if points == peak)
    card = dict(notebook=player["notebook"], ordered_requests=requests.hexdigest(), steps=run["steps"],
                receipts=len(FRAMES) - 1, pictures=len(frames), presses=presses, late_receipt=delayed,
                history=[round(t * 20) for t, _ in history], points=peak, confirmed_at=at)
    return card, frames


def verify(args, case, parent_pin):
    _, control, candidate, judge, reader = DURATION["setup"](args)
    assert control == judge.identity(args.parent) and control["notebook"] == parent_pin
    identities = dict(parent=control, candidate=candidate)
    cameras, cards = {}, {}
    with TemporaryDirectory(dir=args.archive.parent if args.mode == "pack" else None) as tmp:
        root = Path(tmp)
        if args.mode == "pack":
            assert not args.archive.exists()
            archive = root / "pair.tar.xz"
            for role in ROLES:
                judge.installed(args.folder / role / "notebook", identities[role])
            pin = reader.pack({role: args.folder / role for role in ROLES}, archive)["sha256"]
        else:
            archive, pin = args.archive, args.archive_sha256
        assert sha256(archive.read_bytes()).hexdigest() == pin
        reader.restore(archive, ROLES, root / "cameras")
        for role in ROLES:
            folder = root / "cameras" / role
            player = identities[role]
            card, cameras[role] = grade(folder, player, case, judge)
            params = SimpleNamespace(benchmarks=args.benchmarks, source=args.source, kit=args.kit,
                                     notebook=getattr(args, role), pin=player["notebook"])
            card["replay"] = DURATION["replay"](params, judge, folder, card, player, root / role, FRAMES)
            cards[role] = card
        before, after = cameras["parent"], cameras["candidate"]
        assert before.keys() == after.keys()
        changed = next((t for t in before if before[t] != after[t]), None)
        assert changed is None or changed > RETURNED + 4
        if args.mode == "pack":
            args.archive.hardlink_to(archive)
    return dict(game=case["game"], seed=case["seed"], seconds=SECONDS, delayed_ms=WAIT_MS, issued=ISSUED,
                returned=RETURNED, archive=pin, first_picture_difference=changed, players=cards)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    for mode in ("record", "pack", "check"):
        cli = commands.add_parser(mode)
        for field in ("benchmarks", "kit", "source", "cache", "parent", "candidate"):
            cli.add_argument(field, type=lambda p: Path(p).resolve())
        cli.add_argument("pin")
        if mode != "check":
            cli.add_argument("folder", type=lambda p: Path(p).resolve())
        if mode == "record":
            cli.add_argument("role", choices=ROLES)
        else:
            cli.add_argument("archive", type=lambda p: Path(p).resolve())
        if mode == "check":
            cli.add_argument("archive_sha256")
    parsed = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    inputs, prior = configuration(parsed)
    if parsed.mode == "record":
        record(parsed, inputs, prior)
    else:
        print(json.dumps(verify(parsed, inputs, prior), indent=2, allow_nan=False))
