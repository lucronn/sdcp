"""Check the observed reversal, first changed tap and breaks in visual evidence."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from io import BytesIO
from itertools import islice
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from PIL import Image


OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
CAMERA = "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb"
ARCHIVE = "93541f7b6c3da4c94dbaf7d9fd815c79a4172c9a5771cfc77ad17da44650d743"


def samples(args, opening):
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client

    path = args.benchmarks / "unfamiliar-paddle/camera_replay.py"
    assert opening["digest"](path) == CAMERA
    turns = run_path(str(path))["camera_turns"]
    archive = args.benchmarks / "round-entry/score-feedback/games/tilted/pictures.tar.xz"
    assert opening["digest"](archive) == ARCHIVE
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        roles = ["r8", "r389", "r28", "once", "periodic", "r29"]
        assert Recordings(args.benchmarks).restore(archive, roles, root) == 3309
        stream = turns(root / "r29", 299, partial(Client.serialize_request, None))
        return list(islice(stream, 16))


def edit(jpeg, case):
    image = Image.open(BytesIO(jpeg)).convert("RGB")
    assert image.size == (640, 400)
    # Duplicate or remove the runner at the first different decision. Keep
    # the counters and platforms intact and recompress the control as well.
    if case == "duplicate":
        image.paste(image.crop((395, 178, 440, 224)), (208, 178))
    elif case == "empty":
        image.paste(image.getpixel((352, 183)), (395, 178, 440, 224))
    buffer = BytesIO()
    image.save(buffer, "JPEG", quality=94, subsampling=0)
    return buffer.getvalue()


def probe(steps, step, case):
    from agent import Agent, JumpField
    from gga.protocol import ToolSpec

    player = Agent()
    armed = []
    for row, _, packet, tools, _ in steps:
        frame = packet["frame"]
        text = packet["info"]["controls"]
        if case == "other":
            text = text.replace("Jump", "Fire")
        if frame == 48 and case == "refused":
            packet = dict(packet, last_action=dict(packet["last_action"], refused=True, ok=False))
        if frame == 52 and case == "frozen":
            still = steps[11][2]["image"]
            packet = dict(packet, frames=[(t, still) for t, _ in packet["frames"]], image=still)
        if frame == 64:
            if case == "missing":
                packet = dict(packet, frames=packet["frames"][1:])
            if case in ("duplicate", "empty", "recode"):
                frames = [(t, edit(jpeg, case)) for t, jpeg in packet["frames"]]
                packet = dict(packet, frames=frames, image=frames[-1][1])
        action = step(player, (packet, [ToolSpec(**t) for t in tools]), text)
        timer = player.unfamiliar.timing
        if timer.platform and timer.platform.steer:
            armed.append(frame)
        if timer.interrupted:
            break
        if frame < 64:
            assert action == [row["tool"], row["params"]], (case, frame, action)
    view = JumpField.read(packet["image"])
    if case in ("original", "recode"):
        assert frame == 64 and action == ["skip", {}] and armed == [52, 56, 60, 64]
        assert row["tool"] == "press_key" and row["params"] == {"key": "Space", "hold_ms": 100}
    elif case in ("missing", "refused"):
        assert timer.interrupted and action == ["skip", {}]
        assert frame == (48 if case == "refused" else 64)
    else:
        assert frame == 64 and frame not in armed
        assert action == [row["tool"], row["params"]], (case, action)
    if case in ("duplicate", "empty"):
        assert view is None and timer.platform.speed is None
    if case == "other":
        assert timer.platform is None
    return dict(frame=frame, armed=armed, interrupted=timer.interrupted,
                action=action, image=sha256(packet["image"]).hexdigest())


def audit(args):
    path = args.benchmarks / "round-entry/single-opening/opening.py"
    assert sha256(path.read_bytes()).hexdigest() == OPENING
    opening = run_path(str(path))
    opening["installed"](args)
    from agent import PlatformJump

    steps = samples(args, opening)
    cases = ("original", "recode", "duplicate", "empty", "other", "missing", "refused", "frozen")
    results = {case: probe(steps, opening["step"], case) for case in cases}
    model = PlatformJump()
    track = {}
    for _, _, packet, _, _ in steps:
        frame = packet["frame"]
        press = (48, 50) if frame >= 48 else (28, 30) if frame >= 28 else None
        model.observe(packet["image"], frame, press)
        if frame in (44, 48, 52, 64):
            track[frame] = model.previous[1]
    assert model.steer
    before, turn, after = (track[f] for f in (44, 48, 52))
    rise = turn.foot + after.scroll(turn) - after.foot
    assert before.x < turn.x > after.x and rise > .015
    assert model.observe(steps[-1][2]["image"], 72, (48, 50)) is None
    assert not model.steer and model.speed is None and model.turns == 0 and model.takeoff is None
    return dict(notebook=args.pin, archive=ARCHIVE, cases=results, gap_reset=True,
                track={f: v._asdict() for f, v in track.items()}, rise=rise)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(audit(cli.parse_args()), indent=2, allow_nan=False))
