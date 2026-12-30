"""Reproduce the new cameras in order with a single player and two control formats."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
CAMERA = "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb"
PLAN = "7554a7e66a29661e66c38091b63be861186cea79a2b58d1ceecda9dd6dd7959d"


def script(path, pin):
    assert sha256(path.read_bytes()).hexdigest() == pin
    return run_path(str(path))


def audit(args):
    rounds = args.benchmarks / "round-entry"
    entry = script(rounds / "single-opening/opening.py", OPENING)
    entry["installed"](args)
    from agent import Agent
    from evidence import Recordings
    from gga.protocol import ToolSpec
    from kaggle_evaluation.core.relay import Client

    video = script(args.benchmarks / "unfamiliar-paddle/camera_replay.py", CAMERA)
    reader = Recordings(args.benchmarks)
    path = args.episodes / "summary.json"
    panel = entry["read"](path)
    case = entry["pinned"](rounds / "named-controls/registration.json", PLAN)["games"]["jujump"]
    assert panel["registration"] == PLAN and panel["players"]["candidate"] == args.pin
    written, labelled = case["registry"]["controls"], case["labelled_controls"]
    assert written != labelled
    serialize = partial(Client.serialize_request, None)
    player, alternate = Agent(), Agent()
    trials = []
    for delay, pair in zip((0, 250, 450, 650, 850, 1050, 1250), panel["pairs"], strict=True):
        assert pair["delay_ms"] == delay
        folder = args.episodes / str(delay)
        row = pair["live"]["candidate"]
        report = entry["pinned"](folder / "candidate.json", row["report"])
        archive = folder / "candidate.tar.xz"
        assert entry["digest"](archive) == report["archive"]["sha256"] == row["archive"]["sha256"]
        card = report["recorded"]
        assert card["notebook"] == report["replay"]["notebook"] == args.pin
        assert report["delay_ms"] == delay and card["seed"] == case["seed"]
        requests = sha256()
        contact = takeoff = steering = None
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(archive, ["candidate"], root) == report["archive"]["pictures"]
            entry["panel"]["verify_files"](root / "candidate", card["evidence"])
            turns = video["camera_turns"](root / "candidate", card["steps"], serialize)
            for n, (turn, wire, packet, catalog, _) in enumerate(turns, 1):
                frame = turn["frame"]
                if n == 1:
                    assert frame == 4 and not packet["last_action"]
                    assert not trials or player.elapsed > packet["elapsed_s"]
                info = packet["info"]
                assert not {"game_id", "genre", "title", "game"}.intersection(info)
                assert info["controls"] == written and info["description"] == case["registry"]["description"]
                requests.update(bytes.fromhex(wire["wire_sha256"]))
                request = packet, [ToolSpec(**item) for item in catalog]
                recorded = [turn["tool"], turn["params"]]
                assert entry["step"](player, request, written) == recorded, (delay, frame)
                assert entry["step"](alternate, request, labelled) == recorded, (delay, frame)
                model = player.unfamiliar.timing.platform
                if steering is None and model.steer:
                    steering = frame
                if steering and not contact and not model.turns and model.previous:
                    if model.previous[1].supported():
                        assert not model.estimated
                        contact = frame
                if contact and not takeoff and model.turns:
                    takeoff = dict(frame=frame, count=model.turns)
        assert requests.hexdigest() == card["ordered_requests"] == report["replay"]["ordered_requests"]
        assert n == card["steps"] == row["steps"] == report["replay"]["matching"]
        trials.append(dict(delay_ms=delay, matched=n, ordered_requests=requests.hexdigest(),
                           steering=steering, first_settled=contact, next_jump=takeoff))
        print(delay, n, steering, contact, takeoff, file=sys.stderr, flush=True)
    total = sum(t["matched"] for t in trials)
    assert total == 4772
    return dict(notebook=args.pin, summary=entry["digest"](path), written=written, labelled=labelled,
                trials=trials, matched=total, passed=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("episodes", type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(audit(cli.parse_args()), indent=2, allow_nan=False))
