"""Replay the ten new camera streams on one installed player and report the measured releases."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def measure(player, stream, step, card):
    from gga.protocol import ToolSpec

    requests = sha256()
    samples, decisions = [], []
    single_targets = []
    counts = Counter()
    for index, (row, wire, obs, tools, _) in enumerate(stream):
        tick = row["frame"]
        request = obs, [ToolSpec(**item) for item in tools]
        action = step(player, request, obs["info"]["controls"])
        assert action == [row["tool"], row["params"]], tick
        requests.update(bytes.fromhex(wire["wire_sha256"]))
        timing = player.unfamiliar.timing
        aim = timing.aim
        if not index:
            assert tick == 4 and not aim.tried and not aim.shots and not aim.pending
        assert not timing.interrupted
        if len(aim.shots) > len(samples):
            hold, shot = next(reversed(aim.shots.items()))
            # The previous program, possibly shifted by the organizer, determines release.
            probe = decisions[-1]
            assert probe["type"] == "probe" and probe["hold_ms"] == hold * 50
            release = probe["delivered"] + hold
            assert release + 4 <= tick
            samples.append(dict(request=probe["frame"], hold_ms=hold * 50, release=release,
                                observed=tick, dx=shot.dx, dy=shot.dy, width=shot.width,
                                x=shot.projectile.x, y=shot.projectile.y))
        if decisions and decisions[-1]["delivered"] is None:
            assert obs["last_action"]["ok"] and obs["last_action"]["tool"] == "press_key"
            decisions[-1]["delivered"] = tick
        if action[0] == "press_key":
            hold = action[1]["hold_ms"]
            if timing.launch == tick + 4:
                kind = "start"
            elif aim.pending:
                kind = "probe"
            elif len(aim.shots) < 2:
                kind = "fallback"
            elif aim.mode == "angle":
                chosen = aim.angle(obs["image"])
                if chosen is not None:
                    assert chosen * 50 == hold
                    shot = aim.shots[chosen]
                    spots = aim.spots(obs["image"])
                    source, = [p for p in spots if shot.origin.matches(p)]
                    others = [p for p in spots if p != source and not shot.projectile.matches(p)]
                    if len(others) == 1:
                        target, = others
                        single_targets.append(dict(frame=tick, hold_ms=hold, source=[source.x, source.y],
                                                   target=[target.x, target.y]))
                kind = "direction" if chosen else "fallback"
            else:
                assert aim.shots[hold // 50].width == max(s.width for s in aim.shots.values())
                kind = "width"
            counts[kind] += 1
            decisions.append(dict(frame=tick, delivered=None, hold_ms=hold, type=kind))
    assert index + 1 == card["steps"] and requests.hexdigest() == card["ordered_requests"]
    assert len(samples) == len(aim.shots)
    return dict(matched=index + 1, ordered_requests=requests.hexdigest(), mode=aim.mode,
                totals=dict(counts), samples=samples, presses=decisions, single_targets=single_targets)


def replay(args):
    opening = run_path(str(args.benchmarks / "round-entry/single-opening/opening.py"))
    camera = run_path(str(args.benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    panel = opening["read"](args.episodes / "summary.json")
    args.pin = panel["players"]["candidate"]
    opening["installed"](args)
    from agent import Agent
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client

    player = Agent()
    reader = Recordings(args.benchmarks)
    trials = []
    for row in panel["ordinary"] + panel["delayed"]:
        folder = args.episodes / row["game"] / str(row["delay_ms"])
        result = opening["pinned"](folder / "capture.json", row["capture"])
        card = result["players"]["candidate"]
        archive = folder / "pictures.tar.xz"
        assert opening["digest"](archive) == result["archive"]["sha256"] == row["archive"]
        assert card["notebook"] == args.pin
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            assert reader.restore(archive, ["parent", "candidate"], root) == result["archive"]["pictures"]
            stream = camera(root / "candidate", card["steps"], partial(Client.serialize_request, None))
            report = measure(player, stream, opening["step"], card)
        trials.append(dict(game=row["game"], delay_ms=row["delay_ms"], **report))
    assert len(trials) == 10
    matched = sum(t["matched"] for t in trials)
    assert matched * 2 == panel["totals"]["replayed"]
    return dict(player=args.pin, matched=matched, transitions=len(trials) - 1, trials=trials)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build", "episodes"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(replay(cli.parse_args()), indent=2, allow_nan=False))
