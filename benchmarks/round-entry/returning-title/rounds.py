"""Replay all three games on one installed player. Audit what it kept from each round."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def measure(player, folder, count, camera, opening, read_score):
    from gga.protocol import ToolSpec
    from kaggle_evaluation.core.relay import Client

    lives = []
    retained = 0
    last = None
    wires = sha256()
    for row, context, obs, tools, _ in camera(folder, count, partial(Client.serialize_request, None)):
        tick = row["frame"]
        record = obs, [ToolSpec(**tool) for tool in tools]
        action = opening["step"](player, record, obs["info"]["controls"])
        assert action == [row["tool"], row["params"]], tick
        wires.update(bytes.fromhex(context["wire_sha256"]))
        policy = player.unfamiliar.first_round
        if action[0] == "press_key" and policy.launch == tick + 4:
            if not lives:
                assert tick == 4 and not policy.history and not policy.scores and policy.attempts == 0
            else:
                assert policy.pending and policy.pending[0] == tuple(lives[-1]["rhythm_frames"])
                lives[-1]["offered_points"] = policy.pending[2]
            lives.append(dict(start=tick, applied=None, first_play=None, play_requests=0,
                              rhythm_frames=None, opening_motion=[], zero=None, peak=None,
                              peak_at=None, offered_points=None, retained=False))
            last = None
        life = lives[-1]
        if tick == life["start"] + 4:
            assert obs["last_action"]["ok"] and obs["held"]["keys"] == ["Space"]
            life["applied"] = tick
        if action[0] == "press_key" and tick != life["start"]:
            life["play_requests"] += 1
            if life["first_play"] is None:
                life["first_play"] = tick
                life["rhythm_frames"] = list(policy.plan)
                life["opening_motion"] = policy.opening_motion.copy()
                assert len(life["opening_motion"]) == 2
        if policy.count > retained:
            assert len(lives) > 1 and policy.count == retained + 1
            assert policy.history[-1][0] == tuple(lives[-2]["rhythm_frames"])
            lives[-2]["retained"] = True
            retained += 1
        # Independent referee reads only the current score, excluding the persistent high.
        if life["applied"] and tick > life["applied"]:
            for seconds, jpeg in obs["frames"]:
                frame = round(seconds * 20)
                value, _ = read_score(jpeg)
                if last == value and value is not None:
                    if life["zero"] is None and value == 0:
                        life["zero"] = frame
                    if life["zero"] is not None and (life["peak"] is None or value > life["peak"]):
                        life["peak"], life["peak_at"] = value, frame
                last = value
    assert tick == count * 4
    assert policy.count == sum(item["retained"] for item in lives)
    return dict(lives=lives, retained=policy.count, matching=count, ordered_requests=wires.hexdigest())


def check(args):
    rounds = args.benchmarks / "round-entry"
    opening = run_path(str(rounds / "single-opening/opening.py"))
    camera = run_path(str(args.benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    summary = opening["read"](args.episodes.parent / "live.json")
    args.pin = summary["notebook"]
    opening["installed"](args)
    from agent import Agent
    from counter import reader
    from evidence import Recordings

    player = Agent()
    read_score = reader(args.cache / "bundle.js")
    games = {}
    for name in ("dmissile", "bwalls", "liftup"):
        game = summary["games"][name]
        card = game["live"]["recorded"]
        archive = args.episodes / (name + ".tar.xz")
        assert opening["digest"](archive) == game["archive"]["sha256"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "restore"
            assert Recordings(args.benchmarks).restore(archive, ["candidate"], root) == card["distinct"]
            report = measure(player, root / "candidate", card["steps"], camera, opening, read_score)
        assert report["ordered_requests"] == card["ordered_requests"]
        lives = report["lives"]
        assert sum(life["play_requests"] + 1 for life in lives) == card["calls"]["press_key"]
        events = [e for e in game["live"]["titles"]["events"] if e["requested"]]
        for event, life in zip(events, lives, strict=True):
            assert life["start"] == event["packet"] and life["applied"] == event["delivery"]
            assert life["first_play"] == event.get("first_play")
        assert max(r["peak"] for r in lives if r["peak"] is not None) == card["scores"][str(game["seconds"])]["points"]
        games[name] = report
    return dict(notebook=args.pin, resets=len(games) - 1, matching=sum(g["matching"] for g in games.values()), games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "cache", "build", "episodes"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(parser.parse_args()), indent=2, allow_nan=False))
