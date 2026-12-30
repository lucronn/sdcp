"""Verify installed release aiming against two archived short and long presses."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


PARENT = "c0eba70f69e8e5c5ec85eb878c41c87b59e89444ae79cbfb94b5aa3c27860782"
CAMERAS = {
    "mortar": ("c08e13fb382278b0588574a3284a95126056c525a7e8ba947ff61ca9e69c7fd5", "distance", 840),
    "throwm": ("cc0bddccf28556c0f2559254e8a726e680ec8bf5d7f76405396be7b25189c4f9", "angle", 1080),
}


def camera(args, replay, game):
    from evidence import Recordings

    pin, _, long = CAMERAS[game]
    path = args.benchmarks / "round-entry/paired-controls/transfer/games" / game
    card = replay["pinned"](path / "result.json", pin)
    archive = path / "pictures.tar.xz"
    assert card["game"] == game and replay["digest"](archive) == card["archive"]["sha256"]
    library = replay["library"]
    samples = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        assert Recordings(args.benchmarks).restore(archive, card["order"], root) == card["archive"]["pictures"]
        for role, start, ms in (("r31", 12, 100), ("r30", long, 400)):
            player = card["players"][role]
            library["opening"]["panel"]["verify_files"](root / role, player["evidence"])
            records, wires = {}, sha256()
            for row, context, packet, tools, _ in library["requests"](args, root / role, player):
                wires.update(bytes.fromhex(context["wire_sha256"]))
                frame = packet["frame"]
                if frame == start:
                    assert row["tool"] == "press_key" and row["params"] == {"key": "Space", "hold_ms": ms}
                if start - 8 <= frame <= start + 20:
                    assert not {"title", "genre", "game", "game_id"}.intersection(packet["info"])
                    assert not packet["history"]
                    records[frame] = packet, tools
            assert wires.hexdigest() == player["ordered_requests"]
            down = records[start + 4][0]
            assert down["last_action"]["ok"] and down["last_action"]["tool"] == "press_key"
            assert down["program"][0]["end_frame"] == start + 4 + ms // 50
            samples[role] = records
    return samples["r31"], samples["r30"]


def align(record, frame):
    """Translate camera, receipt and input program by the same number of ticks."""
    packet, tools = deepcopy(record)
    shift = packet["frame"] - frame
    packet.update(frame=frame, elapsed_s=frame / 20)
    packet["info"]["remaining_s"] = 60 - frame / 20
    packet["frames"] = [((round(t * 20) - shift) / 20, jpeg) for t, jpeg in packet["frames"]]
    for field in ("frame", "run_frame", "received_frame"):
        packet["last_action"][field] -= shift
    for item in packet["program"]:
        item["start_frame"] -= shift
        item["end_frame"] -= shift
    return packet, tools


def paired(short, long, start):
    """Keep the first release, acknowledge the new skip, then align the recorded 400 ms hold."""
    records = {f: short[f] for f in range(4, 24, 4)}
    last, tools = short[24]
    idle = short[20][0]
    records[24] = dict(last, held=idle["held"], program=idle["program"], program_left_s=0,
                       last_action=dict(last["last_action"], tool="skip")), tools
    for frame in range(28, 41, 4):
        records[frame] = align(long[frame + start - 24], frame)
    return records


def jpeg(image):
    buf = BytesIO()
    image.save(buf, "JPEG", quality=94)
    return buf.getvalue()


def duplicate(picture, mode):
    """Put an identical second flight in the other half of the same board."""
    image = Image.open(BytesIO(picture)).convert("RGB")
    x = 0 if mode == "distance" else image.width // 2
    half = image.crop((x, 0, x + image.width // 2, image.height))
    image.paste(half, (image.width // 2 - x, 0))
    return jpeg(image)


def effects(aim, records):
    """Check measured geometry, then vary the evidence while holding the choices fixed."""
    frames = {round(t * 20): jpg for p, _ in records.values() for t, jpg in p["frames"]}
    assert set(aim.shots) == {2, 8}
    for hold, release in ((2, 18), (8, 36)):
        pictures = [frames[f] for f in range(release, release + 5)]
        assert aim.measure(pictures) == aim.shots[hold]
        assert aim.measure(pictures[:3] + pictures[4:]) is None
        assert aim.measure([pictures[0]] * 5) is None
    # The short projectile is already visible at frame 20 and keeps travelling.
    existing = [frames[f] for f in range(20, 25)]
    assert aim.measure(existing) is None
    if aim.mode == "distance":
        # Leave the existing projectile visible below an overloaded scene.
        image = Image.open(BytesIO(existing[0])).convert("RGB")
        ImageDraw.Draw(image).rectangle((0, 0, 639, 120), fill=(0, 240, 0))
        assert aim.measure([jpeg(image)] + existing[1:]) is None, "unreadable prior"
    short, long = aim.shots[2], aim.shots[8]
    reader = deepcopy(aim)
    reader.pending = False
    reader.tried.update({hold: 2 for hold in reader.probes})
    if aim.mode == "distance":
        assert short.dy < -3 and long.dy < -3 and long.width >= 2 * short.width
        assert reader.choose(frames[18], 4) == 8
        reader.shots = {2: long, 8: short}
        assert reader.choose(frames[18], 4) == 2
    else:
        assert short.dx < -3 and long.dx < -3 and short.dy - long.dy >= 2
        assert reader.choose(frames[18], 4) == 4
        for hold, y in ((2, 270), (8, 160)):
            image = Image.open(BytesIO(frames[18])).convert("RGB")
            ImageDraw.Draw(image).rectangle((290, y - 9, 310, y + 9), fill=(40, 190, 50))
            assert reader.choose(jpeg(image), 4) == hold
    return {h: dict(dx=s.dx, dy=s.dy, width=s.width) for h, s in aim.shots.items()}


def exercise(run, show, delayed, short, long, mode, start, parent):
    from agent import Agent

    opening = {4: 100, 12: 100}
    ordinary = {**opening, 20: 100}
    player = Agent()
    first = run(mode, short, 20, ordinary if parent else opening, player)
    controls = short[4][0]["info"]["controls"]
    heading, legend = controls.split("[Hold]")
    hold, release = legend.split("[Release]")
    checked = []
    for name, legend in (
        ("reversed", f"[Hold]{release}\n[Release]{hold}"),
        ("unrelated hold", f"[Hold] Walk\n[Release]{release}"),
        ("unrelated release", f"[Hold]{hold}[Release] Jump"),
    ):
        records = {f: (dict(p, info=dict(p["info"], controls=heading + legend)), tools)
                   for f, (p, tools) in short.items()}
        other = Agent()
        run(name, records, 20, ordinary, other)
        if not parent:
            assert other.unfamiliar.timing.aim is None
        checked.append(name)
    for name, frame, changes in (
        ("refused", 16, dict(last_action=dict(short[16][0]["last_action"], ok=False, refused=True))),
        ("wrong tool", 20, dict(last_action=dict(short[20][0]["last_action"], tool="press_key"))),
        ("lost release", 20, dict(program=[])),
        ("unexpected hold", 20, dict(held=short[16][0]["held"])),
    ):
        records = dict(short)
        packet, tools = records[frame]
        records[frame] = dict(packet, **changes), tools
        other = Agent()
        run(name, records, 24, opening, other)
        if not parent:
            assert not other.unfamiliar.timing.aim.shots
        checked.append(name)
    result = dict(mode=mode, controls=controls, through_20=first, original_release=[18, start + 12],
                  controls_checked=checked)
    if parent:
        return result

    records = paired(short, long, start)
    expected = {**opening, 24: 400, 40: 600 if mode == "angle" else 700}
    result["paired_presses"] = run("aligned releases", records, 40, expected, player)
    aim = player.unfamiliar.timing.aim
    assert aim.mode == mode
    result["shots"] = effects(aim, records)
    run("clock reset", records, 24, {**opening, 24: 400}, player)
    assert set(player.unfamiliar.timing.aim.shots) == {2}
    checked.extend(["active hold", "clock reset", "existing shot", "missing picture", "stationary",
                    "target shift" if mode == "angle" else "swapped widths"])
    if mode == "distance":
        checked.append("overloaded prior")

    bad = deepcopy(records)
    bad[40][0]["last_action"]["frame"] -= 4
    other = Agent()
    run("stale receipt", bad, 40, {**opening, 24: 400}, other)
    assert set(other.unfamiliar.timing.aim.shots) == {2}
    checked.append("stale receipt")

    ambiguous = dict(records)
    for frame in (20, 24):
        show(ambiguous, frame, [duplicate(image, mode) for _, image in records[frame][0]["frames"]])
    other = Agent()
    run("two departures", ambiguous, 24, {**opening, 24: 100}, other)
    assert not other.unfamiliar.timing.aim.shots
    checked.append("two departures")

    late = dict(records)
    for frame in (20, 24, 28):
        late[frame] = align(records[frame - 4], frame)
    delayed(late, 12, 8, "press_key")
    other = Agent()
    run("late delivery", late, 28, {**opening, 28: 400}, other)
    assert other.unfamiliar.timing.aim.shots == {2: aim.shots[2]}
    checked.append("late delivery")

    # The kit samples the missing interval. Only consecutive pictures can earn credit.
    for end in (24, 32):
        late = dict(records)
        for f in range(28, end + 1, 4):
            p, tools = short[f]
            late[f] = dict(p, program=short[20][0]["program"], held=short[20][0]["held"],
                           program_left_s=0), tools
        delayed(late, 16, end - 16)
        other = Agent()
        complete = end == 24
        run("sampled release", late, end, {**opening, end: 400 if complete else 100}, other)
        assert bool(other.unfamiliar.timing.aim.shots) == complete
        checked.append("consecutive history" if complete else "sampled gap")
    return result


def check(args):
    rounds = args.benchmarks / "round-entry"
    replay = run_path(str(rounds / "still-questions/replay.py"))
    replay["library"]["opening"]["installed"](args)
    faults = run_path(str(rounds / "late-skip/test_faults.py"))
    show = run_path(str(rounds / "returning-title/test_title.py"))["show"]

    def run(*values):
        return faults["check"](replay["play"], *values)

    games = {}
    for game, (_, mode, start) in CAMERAS.items():
        short, long = camera(args, replay, game)
        games[game] = exercise(run, show, faults["delayed"], short, long, mode, start, args.pin == PARENT)
    return dict(notebook=args.pin, games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2, allow_nan=False))
