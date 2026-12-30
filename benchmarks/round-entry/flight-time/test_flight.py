"""Exercise calibrated flight timing on archived releases and controlled camera edits."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


PANEL = "09f273bf05be4dc4c7f54fc37e62f9e91a768d011deebd632ebcb6c4d6c98a6e"
R45 = "16800793c2210e11daf19b7857d4f5cd78bc26c71d680c99537fce223f3c1367"


def camera(args, replay, row):
    from evidence import Recordings

    path = args.benchmarks / "round-entry/release-aim/episodes/mortar" / str(row["delay_ms"])
    card = replay["pinned"](path / "capture.json", row["capture"])
    player = card["players"]["candidate"]
    archive = path / "pictures.tar.xz"
    assert replay["digest"](archive) == card["archive"]["sha256"] == row["archive"]
    assert player["notebook"] == R45 and player["first_shot"]["frame"] == row["delivery"]
    library = replay["library"]
    records, presses, wires = {}, {}, sha256()
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        assert Recordings(args.benchmarks).restore(archive, card["order"], root) == card["archive"]["pictures"]
        folder = root / "candidate"
        library["opening"]["panel"]["verify_files"](folder, player["evidence"])
        for turn, context, packet, tools, _ in library["requests"](args, folder, player):
            wires.update(bytes.fromhex(context["wire_sha256"]))
            assert not {"game", "title", "genre", "game_id"}.intersection(packet["info"])
            frame = packet["frame"]
            if frame <= 200:
                records[frame] = packet, tools
                ms = library["opening"]["physical"]((turn["tool"], turn["params"]))
                assert ms >= 0
                if ms:
                    presses[frame] = ms
    assert wires.hexdigest() == player["ordered_requests"]
    return records, presses


def after_skip(records, due):
    """Keep the footage and the existing neutral program after a newly skipped charge."""
    edited = dict(records)
    idle = records[due][0]
    assert idle["program_left_s"] == 0 and not idle["held"]["keys"]
    for tick in range(due + 4, due + 13, 4):
        packet, tools = records[tick]
        edited[tick] = dict(packet, program=idle["program"], program_left_s=0, held=idle["held"],
                            last_action=dict(packet["last_action"], tool="skip")), tools
    return edited


def controls(run, records, prefix, rounds):
    """Change only the evidence that would authorize another deferral."""
    from agent import Agent
    from gga.protocol import Observation

    show = run_path(str(rounds / "returning-title/test_title.py"))["show"]
    helpers = run_path(str(rounds / "release-aim/test_aim.py"))
    delayed = run_path(str(rounds / "late-skip/test_faults.py"))["delayed"]
    player = Agent()
    run("calibrate", records, 160, prefix, player)
    timing = player.unfamiliar.timing
    assert timing.press == (136, 156) and 20 in timing.aim.shots
    observed = Observation(**records[160][0])
    assert timing.aim.in_flight(observed, timing.press, 20)
    assert not timing.aim.in_flight(observed, (137, 157), 20)
    assert not timing.aim.in_flight(observed, (124, 144), 20)
    assert not timing.aim.in_flight(observed, (142, 156), 20)
    assert not timing.aim.in_flight(observed, timing.press, 14)
    single = deepcopy(timing.aim)
    single.shots = {20: timing.aim.shots[20]}
    assert not single.in_flight(observed, timing.press, 20)
    for frames in (observed.frames[:-1], observed.frames[1:] + observed.frames[:1]):
        assert not timing.aim.in_flight(Observation(**dict(records[160][0], frames=frames)), timing.press, 20)

    rejected = []
    recent = [image for _, image in observed.frames]
    # This shot is in the right half. Duplicate that half into the left.
    twins = [helpers["duplicate"](image, "angle") for image in recent]
    for name, pictures in (
        ("two matching shots", twins),
        ("stationary", [recent[-1]] * 4),
        ("reversed motion", recent[::-1]),
        ("missing middle", [recent[0], recent[1], records[156][0]["image"], recent[3]]),
        ("inconsistent speed", [recent[0], recent[3], recent[1], recent[2]]),
    ):
        changed = dict(records)
        show(changed, 160, pictures)
        assert not timing.aim.in_flight(Observation(**changed[160][0]), timing.press, 20), name
        rejected.append(name)

    # Reset while the next charge is deferred. Verify a fresh start and empty calibration.
    run("new game", records, 12, {4: 100, 12: 100}, player)
    assert not player.unfamiliar.timing.aim.shots
    checked = {}
    edited = after_skip(records, 160)
    # At age eight the same rising track would still be at its age-four height.
    stale = dict(edited)
    show(stale, 164, recent)
    run("stale position", stale, 164, {**prefix, 164: 1000})
    checked["stale position"] = 164

    # Advance the clock with a late skip. Even repeated outward pixels cannot
    # extend a release indefinitely. A gap in the shot itself earns no credit.
    for start, end in ((152, 168), (156, 168), (160, 172)):
        late = dict(edited)
        if start == 160:
            show(late, end, [jpeg for _, jpeg in observed.frames])
        delayed(late, start, end - start)
        player = Agent()
        name = f"skip delivered at {end} from {start}"
        # The missing release exhausted the second 1 s probe. Use the widest
        # remaining measurement, taken after a 700 ms hold.
        hold = 700 if start == 152 else 1000
        run(name, late, end, {**prefix, end: hold}, player)
        assert (20 in player.unfamiliar.timing.aim.shots) == (start != 152)
        checked[name] = end

    # The actual key-down moves four frames later. Align the recorded key and
    # camera together, including the neutral tail and the new release at 160.
    late = dict(records)
    for frame in range(140, 169, 4):
        late[frame] = helpers["align"](edited[frame - 4], frame)
    delayed(late, 132, 8, "press_key")
    player = Agent()
    run("late charge", late, 164, prefix, player)
    assert player.unfamiliar.timing.press == (140, 160)
    assert 20 in player.unfamiliar.timing.aim.shots
    checked["late charge deferred"] = 164

    # Corrupt the post-skip receipt while still offering usable flight pixels.
    for name, change in (
        ("refused", dict(ok=False, refused=True, error="refused")),
        ("wrong tool", dict(tool="press_key")),
        ("stale", dict(frame=160)),
    ):
        broken = deepcopy(edited)
        broken[164][0]["last_action"].update(change)
        run(name, broken, 172, prefix)
        checked[name] = None
    return dict(replies=checked, rejected_motion=rejected, reset=True)


def check(args):
    from_records = args.benchmarks / "round-entry"
    replay = run_path(str(from_records / "still-questions/replay.py"))
    replay["library"]["opening"]["installed"](args)
    faults = run_path(str(from_records / "late-skip/test_faults.py"))
    panel = replay["pinned"](from_records / "release-aim/episodes/summary.json", PANEL)
    from agent import Agent

    def run(*values):
        return faults["check"](replay["play"], *values)

    response = dict(notebook=args.pin, cameras=[])
    for row in panel["ordinary"] + panel["delayed"]:
        if row["game"] != "mortar":
            continue
        records, presses = camera(args, replay, row)
        due = 160 + row["delivery"] - 16
        assert presses[due] == presses[due - 28] == 1000
        prefix = {f: ms for f, ms in presses.items() if f < due}
        player = Agent()
        if args.pin == R45:
            charge = due
            source = records
        else:
            charge = due + 4
            source = after_skip(records, due)
        run("recorded flight", source, charge, {**prefix, charge: 1000}, player)
        shot = player.unfamiliar.timing.aim.shots[20]
        assert shot.dy < -4 and abs(shot.dx) < 1
        response["cameras"].append(dict(delay_ms=row["delay_ms"], original_due=due,
                                        release=due - 4, next_request=charge, dy=shot.dy, width=shot.width))
        if not row["delay_ms"] and args.pin != R45:
            response["edited"] = controls(run, records, prefix, from_records)
    assert len(response["cameras"]) == 5
    return response


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2, allow_nan=False))
