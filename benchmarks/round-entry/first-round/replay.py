"""Feed the verified games to one installed player in order, resetting only the game clock."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
opening = run_path(str(HERE.parent / "single-opening/opening.py"))
digest, pinned, read = (opening[k] for k in ("digest", "pinned", "read"))


def requests(args, folder, card):
    from kaggle_evaluation.core.relay import Client

    camera = run_path(str(args.benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    return camera(folder, card["steps"], partial(Client.serialize_request, None))


def replay(args, player, folder, card):
    from gga.protocol import Observation, ToolSpec, validate

    opening["panel"]["verify_files"](folder, card["evidence"])
    stream = requests(args, folder, card)
    wires = sha256()
    held = 0
    presses = []
    frames = []
    for i, (record, context, packet, catalog, _) in enumerate(stream, 1):
        assert packet["frame"] == 4 * i and packet["elapsed_s"] == i / 5
        assert not {"title", "game", "game_id", "genre"}.intersection(packet["info"])
        wires.update(bytes.fromhex(context["wire_sha256"]))
        obs = Observation(**packet)
        frames.extend(sha256(image).digest() for _, image in obs.frames)
        actual = player.step(obs, [ToolSpec(**s) for s in catalog])
        validate(actual.tool, actual.params, obs.info["width"], obs.info["height"])
        assert not (actual.meta or {}).get("error")
        expected = record["tool"], record["params"]
        assert (actual.tool, actual.params) == expected, (folder, obs.frame, expected, actual)
        if obs.held["keys"] or obs.held["buttons"] or obs.program_left_s:
            assert actual.tool == "skip"
            held += 1
        if actual.tool == "press_key":
            presses.append([obs.frame, actual.params.get("hold_ms", 100)])
    assert i == card["steps"] == 299 and wires.hexdigest() == card["ordered_requests"]
    freezes = []
    frame = 1
    for key, run in groupby(frames):
        length = sum(1 for _ in run)
        if length >= 20:
            during_freeze = [tick for tick, _ in presses if frame <= tick < frame + length]
            freezes.append(dict(first=frame, seconds=frame / 20, length=length,
                                image=key.hex(), press_requests=during_freeze))
        frame += length
    assert frame == 1197
    return dict(requests=i, ordered_requests=wires.hexdigest(), skips_while_held=held,
                presses=len(presses), first_two_presses=presses[:2], identical_frames=freezes)


def compare_input(args, folder, card, tick, edit):
    """Replay the same prefix independently. Stop at the one modified request."""
    from agent import Agent
    from gga.protocol import ToolSpec

    player = Agent()
    for record, context, packet, catalog, _ in requests(args, folder, card):
        text = packet["info"]["controls"]
        specs = [ToolSpec(**s) for s in catalog]
        expected = [record["tool"], record["params"]]
        if packet["frame"] == tick:
            if edit == "still picture":
                # Keep all four timestamps and repeat the previous observation.
                frames = [(t, previous) for t, _ in packet["frames"]]
                packet = dict(packet, frames=frames, image=previous)
            elif edit == "gesture wording":
                text = text.replace("Launch", "Fire")
                assert text != packet["info"]["controls"]
            else:
                raise ValueError(edit)
            reply = opening["step"](player, (packet, specs), text)
            return dict(frame=tick, request=context["wire_sha256"], edit=edit,
                        recorded=expected, modified=reply)
        assert opening["step"](player, (packet, specs), text) == expected
        previous = packet["image"]
    raise ValueError("Missing intervention frame")


def check(args):
    summary = read(HERE / "episodes/summary.json")
    plan = pinned(HERE / "registration.json", summary["registration"])
    freeze = pinned(HERE / "freeze.json", plan["freeze"])
    args.pin = summary["players"][args.role]
    assert opening["installed"](args) == freeze["players"][args.role]
    from agent import Agent
    from evidence import Recordings

    player = Agent()
    reader = Recordings(args.benchmarks)
    games = {}
    for name in plan["names"]:
        row = summary["games"][name]
        directory = HERE / "episodes/games" / name
        capture = pinned(directory / "capture.json", row["capture"])
        assert capture["registration"] == summary["registration"] and capture["game"] == name
        card = capture["players"][args.role]
        assert card["notebook"] == args.pin
        archive = directory / "pictures.tar.xz"
        assert digest(archive) == capture["archive"]["sha256"]
        with TemporaryDirectory() as root:
            base = Path(root) / "camera"
            assert reader.restore(archive, capture["order"], base) == capture["archive"]["pictures"]
            games[name] = replay(args, player, base / args.role, card)
            if args.role == "candidate" and name == "bwalls":
                games[name]["diagnostic"] = compare_input(args, base / args.role, card, 56, "still picture")
            if args.role == "candidate" and name == "dmissile" and not games[name]["presses"]:
                games[name]["diagnostic"] = compare_input(args, base / args.role, card, 4, "gesture wording")
    assert len(games) == 4
    return dict(role=args.role, notebook=args.pin, summary=digest(HERE / "episodes/summary.json"),
                games=games, matching=sum(g["requests"] for g in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("role", choices=("parent", "candidate"))
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2))
