"""Reproduce the first decision change and alter one piece of visual evidence."""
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


ARCHIVE = "c3e25bc0be175050c060d3002cc02ed2636c117f49c3e87fb009f5acc19335f5"
OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
CAMERA = "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb"


def samples(args, opening):
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client

    script = args.benchmarks / "unfamiliar-paddle/camera_replay.py"
    assert opening["digest"](script) == CAMERA
    turns = run_path(str(script))["camera_turns"]
    archive = args.benchmarks / "round-entry/named-controls/episodes/jujump/candidate.tar.xz"
    assert opening["digest"](archive) == ARCHIVE
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        Recordings(args.benchmarks).restore(archive, ["candidate"], root)
        stream = turns(root / "candidate", 2999, partial(Client.serialize_request, None))
        return list(islice(stream, 14))


def edit(jpeg, case):
    """Development-only probes, all JPEG controls get the same compression."""
    image = Image.open(BytesIO(jpeg)).convert("RGB")
    assert image.size == (640, 400)
    if case in ("shift", "near"):
        # Keep both counters and the lower support. Change only the exposed
        # strip of the upper ledge on the last four frames.
        bar = image.crop((176, 10, 301, 34))
        image.paste(image.crop((176, 36, 301, 60)), (176, 10))
        x = 279 if case == "near" else 342
        background = image.crop((x, 10, x + bar.width, 34)).convert("L").point(lambda v: 255 if v > 180 else 0)
        image.paste(bar, (x, 10), background)
    elif case == "extra":
        image.paste(image.crop((244, 56, 295, 114)), (370, 95))
    elif case == "empty":
        image.paste(image.getpixel((305, 150)), (130, 10, 510, 390))
    elif case == "palette":
        red, green, blue = image.split()
        image = Image.merge("RGB", (green, blue, red))
    out = BytesIO()
    image.save(out, "JPEG", quality=94, subsampling=0)
    return out.getvalue()


def run(steps, step, case):
    from agent import Agent, JumpField
    from gga.protocol import ToolSpec

    player = Agent()
    for turn, _, packet, tools, _ in steps:
        frame = packet["frame"]
        text = packet["info"]["controls"]
        if case == "nonjump":
            text = text.replace("to jump", "to turn")
        if case == "palette" or (frame == 56 and case in ("near", "shift", "extra", "empty", "recode")):
            frames = [(t, edit(jpeg, case)) for t, jpeg in packet["frames"]]
            packet = dict(packet, frames=frames, image=frames[-1][1])
        if frame == 56 and case == "refused":
            packet = dict(packet, last_action=dict(packet["last_action"], refused=True, ok=False))
        if frame == 56 and case == "missing":
            packet = dict(packet, frames=packet["frames"][1:])
        request = packet, [ToolSpec(**tool) for tool in tools]
        action = step(player, request, text)
        if frame < 56:
            assert action == [turn["tool"], turn["params"]], (case, frame, action)
    assert frame == 56 and turn["tool"] == "skip"
    timer = player.unfamiliar.timing
    view = JumpField.read(packet["image"])
    assert action == (["press_key", dict(key="Space", hold_ms=100)]
                      if case in ("original", "recode", "palette", "near") else ["skip", {}]), (case, action)
    if case in ("refused", "missing"):
        assert timer.interrupted
    if case == "nonjump":
        assert timer.platform is None
    if case in ("extra", "empty"):
        assert view is None
    return dict(frame=frame, image=sha256(packet["image"]).hexdigest(), action=action,
                interrupted=timer.interrupted, field=view._asdict() if view else None)


def audit(args):
    path = args.benchmarks / "round-entry/single-opening/opening.py"
    assert sha256(path.read_bytes()).hexdigest() == OPENING
    opening = run_path(str(path))
    opening["installed"](args)
    from agent import PlatformJump

    steps = samples(args, opening)
    cases = ("original", "recode", "near", "shift", "palette", "extra", "empty", "nonjump", "refused", "missing")
    results = {name: run(steps, opening["step"], name) for name in cases}
    normal = results["recode"]["field"]
    moved = results["shift"]["field"]
    assert moved["ledges"][0][0] > normal["ledges"][0][0] + .24
    for key in ("x", "foot", "size", "color"):
        assert normal[key] == moved[key]
    assert normal["ledges"][1:] == moved["ledges"][1:]
    # A gap in delivery invalidates the old velocity and tap count.
    model = PlatformJump()
    for _, _, packet, _, _ in steps[2:-1]:
        frame = packet["frame"]
        press = (48, 50) if frame >= 48 else (28, 30)
        model.observe(packet["image"], frame, press)
    assert model.steer
    assert model.observe(steps[-1][2]["image"], 60, (48, 50)) is None
    assert model.speed is None and not model.steer and model.turns == 0
    return dict(notebook=args.pin, archive=ARCHIVE, cases=results, gap_reset=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(audit(cli.parse_args()), indent=2, allow_nan=False))
