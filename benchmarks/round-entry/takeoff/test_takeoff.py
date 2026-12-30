"""Check motion recovery on five archived revision 48 openings."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from itertools import islice
import json
from os import environ
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


PANEL = "dbdb20106853435ee56edc20c01d462577315e342e461705cc2e1f5c65572d5c"
PARENT = "a76804963d66d10a0cacdb0d91670db975b5d5631ce5f5468ad602644dd9a034"
OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
CAMERA = "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb"


def previous(build, digest):
    """Recover the exact prior agent without requiring a second installation."""
    patch = Path(__file__).resolve().with_name("takeoff.patch")
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "agent.py"
        source.write_bytes((build / "modules/agent.py").read_bytes())
        run(["git", "apply", "--reverse", patch], cwd=tmp, check=True,
            env=dict(environ, GIT_CEILING_DIRECTORIES=tmp))
        assert digest(source) == PARENT
        return run_path(str(source))


def reply(player, step, packet, tools):
    from gga.protocol import ToolSpec

    request = packet, [ToolSpec(**item) for item in tools]
    return step(player, request, packet["info"]["controls"])


def adverse(steps, step):
    from agent import Agent

    # Alter only the late delivery in the +250 ms opening. Preserve the timestamps
    # and current picture when perturbing the earlier samples.
    result = {}
    for kind in ("missing", "refused", "shuffled", "frozen"):
        player = Agent()
        for turn, _, packet, tools, _ in steps:
            frame = packet["frame"]
            if frame == 52:
                frames = packet["frames"]
                if kind == "missing":
                    packet = dict(packet, frames=frames[1:])
                elif kind == "refused":
                    packet = dict(packet, last_action=dict(packet["last_action"], refused=True, ok=False))
                else:
                    order = (0, 2, 1, 3) if kind == "shuffled" else (3, 3, 3, 3)
                    packet = dict(packet, frames=[(t, frames[i][1]) for (t, _), i in zip(frames, order, strict=True)])
            action = reply(player, step, packet, tools)
            assert action == [turn["tool"], turn["params"]]
            if frame < 52:
                continue
            timing = player.unfamiliar.timing
            model = timing.platform
            assert action == ["skip", {}] and not model.estimated and not model.steer
            if kind in ("missing", "refused"):
                assert frame == 52 and timing.interrupted
                break
            assert not timing.interrupted and model.speed is None
            if frame == 56:
                break
        assert frame == (52 if kind in ("missing", "refused") else 56)
        result[kind] = dict(through=frame, interrupted=timing.interrupted)
    return result


def dormant(steps, prior):
    """Isolated observer checks without a velocity strip, outside policy replay."""
    from agent import PlatformJump

    pictures = {p["frame"]: p["image"] for _, _, p, _, _ in steps}
    old, new = prior(), PlatformJump()
    for model in (old, new):
        for frame in (44, 52, 56):
            assert model.observe(pictures[frame], frame, (52, 54)) is None
        assert model.turns == 1 and not model.previous[1].supported()
        # Stationary but airborne. Repeating this picture cannot restore lift.
        assert model.observe(pictures[56], 60, None) is None
        assert model.turns == 1 and not model.steer
        # Moving across the edge at 68. Only the next observation settles.
        assert model.observe(pictures[64], 64, None) is None
        assert model.observe(pictures[68], 68, None) is None
        assert model.previous[1].supported() and model.turns == 1 and not model.steer
        assert model.observe(pictures[72], 72, (72, 74)) is None
        assert not model.steer
    assert old.turns == 1 and new.turns == 0
    for model in (old, new):
        model.observe(pictures[76], 76, (72, 74))
        assert model.steer
    assert old.turns == 2 and new.turns == 1
    result = dict(delivery=72, previous_count=old.turns, count=new.turns, moving=True, unsupported=True)
    assert new.observe(pictures[80], 84, None) is None
    assert new.speed is None and not new.steer and new.turns == 0 and not new.estimated
    return dict(result, gap_reset=True)


def compare(steps, step, parent, delay, delivery, difference):
    from agent import Agent, JumpField

    old, new = parent(), Agent()
    result = dict(delay_ms=delay, delivery=delivery)
    for index, (turn, _, packet, tools, _) in enumerate(steps, 1):
        frame = packet["frame"]
        recorded = [turn["tool"], turn["params"]]
        assert reply(old, step, packet, tools) == recorded
        action = reply(new, step, packet, tools)
        before, after = old.unfamiliar.timing.platform, new.unfamiliar.timing.platform
        if frame <= delivery:
            assert not before.steer and not after.steer
        if frame == delivery:
            receipt = packet["last_action"]
            assert receipt["ok"] and receipt["tool"] == "press_key" and receipt["frame"] == delivery
            assert after.turns == 1 and after.estimated == bool(delay)
            incoming = after.previous[1]
            if delay:
                assert before.speed is None and before.turns == 0
                assert [round(t * 20) for t, _ in packet["frames"]] == list(range(frame - 3, frame + 1))
                track = [JumpField.read(image) for _, image in packet["frames"]]
                assert all(p and not p.supported() for p in track)
                assert all(a.x > b.x for a, b in zip(track, track[1:]))
                assert after.speed == (track[-1].x - track[0].x) / 3
            result.update(estimated=after.estimated, speed=after.speed, image=turn["image_sha256"])
        if frame == delivery + 4:
            view = after.previous[1]
            assert after.steer and after.turns == 2 and after.estimated == bool(delay)
            assert before.steer == (delay == 0)
            assert view.foot < incoming.foot and (view.x - incoming.x) * result["speed"] < 0
            result.update(response=frame, previous_steering=before.steer, steering=after.steer)
        if action != recorded:
            assert frame == difference and recorded == ["skip", {}]
            assert action == ["press_key", dict(key="Space", hold_ms=100)]
            return dict(result, matched=index - 1, first_change=frame, old=recorded, new=action)
    assert difference is None and frame == 120
    return dict(result, matched=index, first_change=None)


def audit(args):
    rounds = args.benchmarks / "round-entry"
    entry = rounds / "single-opening/opening.py"
    assert sha256(entry.read_bytes()).hexdigest() == OPENING
    opening = run_path(str(entry))
    opening["installed"](args)
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client

    parent = previous(args.build, opening["digest"])
    episodes = rounds / "landing/episodes"
    panel = opening["pinned"](episodes / "summary.json", PANEL)
    camera = args.benchmarks / "unfamiliar-paddle/camera_replay.py"
    assert opening["digest"](camera) == CAMERA
    turns = run_path(str(camera))["camera_turns"]
    serialize = partial(Client.serialize_request, None)
    trials = []
    # Pinned press deliveries and expected first action differences.
    expected = {0: (48, None), 250: (52, 60), 450: (56, 60), 650: (60, 64), 850: (64, 72)}
    assert [pair["delay_ms"] for pair in panel["pairs"]] == list(expected)
    for pair in panel["pairs"]:
        delay = pair["delay_ms"]
        row = pair["live"]["candidate"]
        archive = episodes / str(delay) / "candidate.tar.xz"
        assert opening["digest"](archive) == row["archive"]["sha256"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "camera"
            count = Recordings(args.benchmarks).restore(archive, ["candidate"], root)
            assert count == row["archive"]["pictures"]
            stream = turns(root / "candidate", row["steps"], serialize)
            steps = list(islice(stream, 30))
        trials.append(compare(steps, opening["step"], parent["Agent"], delay, *expected[delay]))
        if delay == 250:
            controls = adverse(steps, opening["step"])
            observers = dormant(steps, parent["PlatformJump"])
    return dict(notebook=args.pin, panel=PANEL, trials=trials, adverse=controls, dormant=observers)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(audit(cli.parse_args()), indent=2, allow_nan=False))
