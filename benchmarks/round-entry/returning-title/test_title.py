"""Exercise returned titles through the notebook's installed, public Agent.step interface."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


PARENT = "f2c8e31715dc7612a030220322a0fd9f4487e68828e0c8a86022cfb0fd523fcb"
CAMERAS = {
    "bwalls": ("first-round/episodes/games/bwalls/capture.json",
               "5b2eed2bba071c4c5c8f242b21150c5e9d938b001eb418d526fa7234cab0478c", 388),
    "liftup": ("first-round/episodes/games/liftup/capture.json",
               "e1dbb652462fe3ec8a083498fdd2beacab8535255a0f2cb563f85952d9c86297", 624),
    "dmissile": ("sampled-history/duration.json",
                 "362d85ff5b8beb73d79949373888f55f76ce6bb8d275afd956a1bc8046294cce", 1340),
    "count": ("visual-cues/episodes/games/count/capture.json",
              "feddbfec38be5726fdee741c3304bcb8ad544bbef1e6a514246d561beb8612f4", None),
}


def camera(args, replay, game):
    from evidence import Recordings

    name, pin, boundary = CAMERAS[game]
    path = args.benchmarks / "round-entry" / name
    card = replay["pinned"](path, pin)
    assert card["game"] == game
    if "recorded" in card:
        player, roles = card["recorded"], ["candidate"]
        archive = path.parent / "ten-minutes.tar.xz"
    else:
        player, roles = card["players"]["candidate"], card["order"]
        archive = path.parent / "pictures.tar.xz"
    assert replay["digest"](archive) == card["archive"]["sha256"]
    library = replay["library"]
    opening = library["opening"]
    wires = sha256()
    records, presses = {}, {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        assert Recordings(args.benchmarks).restore(archive, roles, root) == card["archive"]["pictures"]
        folder = root / "candidate"
        opening["panel"]["verify_files"](folder, player["evidence"])
        for row, context, packet, tools, _ in library["requests"](args, folder, player):
            wires.update(bytes.fromhex(context["wire_sha256"]))
            assert not {"title", "genre", "game", "game_id"}.intersection(packet["info"])
            frame = packet["frame"]
            if boundary and frame > boundary + 48:
                continue
            assert frame == 4 * (len(records) + 1) and not packet["history"]
            records[frame] = packet, tools
            ms = opening["physical"]((row["tool"], row["params"]))
            assert ms >= 0
            if ms:
                presses[frame] = ms
    assert wires.hexdigest() == player["ordered_requests"]
    assert presses[4] == 100 and len(presses) == player["calls"]["press_key"]
    return records, presses, wires.hexdigest()


def show(records, frame, images):
    packet, tools = records[frame]
    frames = [(t, image) for (t, _), image in zip(packet["frames"], images, strict=True)]
    records[frame] = dict(packet, frames=frames, image=images[-1]), tools


def restart_receipt(source, rejected):
    """Keep the game clock running after an edited launch. Construct only the resulting input program."""
    records = dict(source)
    start = 392
    delivery = records[8][0]
    down, idle = delivery["program"]
    down = dict(down, start_frame=start, end_frame=start + 2)
    idle = dict(idle, start_frame=start + 2, end_frame=start + 2 + delivery["info"]["watchdog_frames"])
    for frame in range(start, max(records) + 1, 4):
        original, tools = records[frame]
        packet = dict(original)
        if frame == start:
            receipt = dict(packet["last_action"], tool="press_key")
            if rejected:
                receipt.update(ok=False, refused=True, error="refused")
            packet["last_action"] = receipt
        if not rejected:
            packet["program"] = [idle]
            if frame == start:
                packet.update(program=[down, idle], held=delivery["held"], program_left_s=0.1)
        records[frame] = packet, tools
        if rejected and frame > start:
            # Offer the original moving pictures again despite a broken receipt.
            show(records, frame, [jpeg for _, jpeg in source[frame - start + 8][0]["frames"]])
    return records


def controls(run, source, presses, parent):
    from agent import Agent

    results = {}
    title, partial = source[388][0]["image"], source[384][0]["image"]
    opening = source[4][0]["image"]
    assert title != partial != opening

    def trial(name, records, end, expected):
        player = Agent()
        run(name, records, end, expected, player)
        run(name + " reset", source, 16, {4: 100, 16: 100}, player)
        results[name] = dict(through=end, presses=len(expected), last_press=max(expected, default=None), reset=[4, 16])

    # Move the complete return to a different instant, while the old key is up.
    for name, images, new in (
        ("shifted return", [title] * 4, 128),
        ("partial title", [partial] * 4, None),
        ("ordinary pause", [source[100][0]["image"]] * 4, None),
        ("three fresh matches", [partial, title, title, title], 132),
    ):
        records = dict(source)
        show(records, 128, images)
        show(records, 132, [title] * 4 if new else images)
        expected = presses if parent or not new else {**presses, new: 100}
        trial(name, records, new or 132, expected)

    # The opening itself changes pixels. It must not trigger a regular gameplay press.
    records = dict(source)
    show(records, 64, [title] * 4)
    trial("before quiet interval", records, 64, {**presses, 64: 100} if parent else presses)

    # Replace the first board with the stationary opening. Only the launch occurred.
    records = dict(source)
    released = source[12][0]
    for frame in range(12, 149, 4):
        packet, tools = source[frame]
        records[frame] = dict(packet, held=released["held"], program_left_s=0, program=released["program"],
                              last_action=dict(packet["last_action"], tool="skip")), tools
        show(records, frame, [opening] * 4)
    trial("no departure", records, 148, {4: 100})
    for frame in range(12, 128, 4):
        show(records, frame, [released["image"]] * 4)
    trial("returned before any gameplay press", records, 128, {4: 100, 128: 100} if parent else {4: 100})

    for name, goal in (("no replay permission", "Get the highest score you can."),
                       ("one life", "Get the highest score you can. You have one life.")):
        records = {f: (dict(p, info=dict(p["info"], description=goal)), tools) for f, (p, tools) in source.items()}
        trial(name, records, 388, presses)

    heading, legend = source[4][0]["info"]["controls"].split("\n", 1)
    for clause, end, expected in (("After a loss, there are no more attempts.", 388, presses),
                                  ("After a loss, tap Enter to start another game.", 4, {})):
        text = f"{heading} {clause}\n{legend}"
        records = {f: (dict(p, info=dict(p["info"], controls=text)), tools) for f, (p, tools) in source.items()}
        trial(clause, records, end, expected)

    packet, tools = source[96]
    info = packet["info"]
    faults = {
        "wrong receipt": dict(last_action=dict(packet["last_action"], tool="press_key")),
        "broken timeline": dict(elapsed_s=packet["elapsed_s"] - 0.05),
        "unexpected hold": dict(held=dict(packet["held"], keys=["Space"])),
        "changed objective": dict(info=dict(info, description="Get as many points as possible.")),
        "conflicting key": dict(info=dict(info, controls=info["controls"] + " Tap Enter to start again.")),
    }
    for name, edit in faults.items():
        records = {**source, 96: (dict(packet, **edit), tools)}
        trial(name, records, 396, presses)
    if not parent:
        for rejected in (False, True):
            name = "rejected restart" if rejected else "no departure after restart"
            trial(name, restart_receipt(source, rejected), 436, {**presses, 388: 100})
    return results


def check(args):
    rounds = args.benchmarks / "round-entry"
    replay = run_path(str(rounds / "still-questions/replay.py"))
    replay["library"]["opening"]["installed"](args)
    faults = run_path(str(rounds / "late-skip/test_faults.py"))

    def run(*values):
        return faults["check"](replay["play"], *values)

    parent = args.pin == PARENT
    results = {}
    for game, (_, _, boundary) in CAMERAS.items():
        records, presses, wire = camera(args, replay, game)
        frame = boundary or max(records)
        expected = presses if parent or not boundary else {**presses, frame: 100}
        run(game, records, frame, expected)
        if boundary:
            packet = records[frame][0]
            assert frame > max(presses) and all(image == packet["image"] for _, image in packet["frames"])
            assert records[frame - 4][0]["image"] != packet["image"]
        changed = boundary is not None and not parent
        results[game] = dict(original_requests=wire, matched=frame // 4 - int(changed),
                             original_presses=len(presses), new_tap=frame if changed else None)
        if game == "bwalls":
            edited = controls(run, records, presses, parent)
        if game == "count":
            puzzle = dict(records)
            for tick in range(1120, 1197, 4):
                show(puzzle, tick, [records[4][0]["image"]] * 4)
            run("puzzle title", puzzle, 1196, presses)
            edited["puzzle title"] = dict(through=1196, presses=len(presses), last_press=max(presses))
    return dict(notebook=args.pin, cameras=results, edited=edited)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2, allow_nan=False))
