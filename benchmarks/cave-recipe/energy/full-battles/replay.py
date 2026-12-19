"""Replay the actual notebook until its first different reply to a recorded opening."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from types import SimpleNamespace


def capture(run, target, seconds):
    def lines(path):
        return [json.loads(line) for line in path.read_bytes().splitlines()]

    steps = lines(run / "policy/policy.jsonl")
    turns = lines(run / "turns.jsonl")
    receipt = json.loads((run / "practice.json").read_bytes())
    samples, pictures = [], {}
    for row, step in zip(turns, steps, strict=True):
        if row["seconds"] > seconds:
            break
        frame = row["frame"]
        assert frame == step["frame"] and row["previous"] == step["receipt"]
        image = (run / "opening" / f"{frame:05d}.jpg").read_bytes()
        key = sha256(image).hexdigest()
        assert key == row["image_sha256"]
        pictures[key] = image
        samples.append(
            dict(
                frame=frame,
                seconds=row["seconds"],
                grid=row["grid_frames"],
                fps=row["fps"],
                picture=key,
                held=step["held"],
                receipt=step["receipt"],
                action=[row["tool"], row["params"]],
            )
        )
    assert samples
    metadata = dict(
        source=receipt["source_sha256"],
        notebook=receipt["notebook_sha256"],
        samples=samples,
    )
    with tarfile.open(target, "x:xz", preset=2) as tape:

        def add(name, data):
            item = tarfile.TarInfo(name)
            item.size = len(data)
            tape.addfile(item, BytesIO(data))

        add("turns.json", json.dumps(metadata, separators=(",", ":")).encode())
        for h, data in pictures.items():
            add(h + ".jpg", data)


def play(runtime, kit, archives):
    sys.path[:0] = [str(runtime.resolve()), str(kit.resolve())]
    import agent

    actual = Path(agent.__file__).resolve()
    assert actual == runtime.resolve() / "agent.py"
    identity = sha256(actual.read_bytes()).hexdigest()
    game = json.loads((kit / "games.json").read_bytes())["games"]["cavebots"]
    data = {}
    for archive in archives:
        player = agent.Agent()
        pictures = {}
        with tarfile.open(archive, "r|xz") as tape:
            for member in tape:
                if member.name == "turns.json":
                    trace = json.load(tape.extractfile(member))
                elif member.name.endswith(".jpg"):
                    pictures[member.name[:-4]] = tape.extractfile(member).read()
        assert all(sha256(image).hexdigest() == h for h, image in pictures.items())
        match, fork, actions = 0, None, []
        for row in trace["samples"]:
            info = dict(
                description=game["description"],
                controls=game["controls"],
                width=1600,
                height=900,
                fps=row["fps"],
                grid_frames=row["grid"],
            )
            obs = SimpleNamespace(
                elapsed_s=row["seconds"],
                frame=row["frame"],
                image=pictures[row["picture"]],
                last_action=row["receipt"],
                held=row["held"],
                info=info,
            )
            reply = player.step(obs, [])
            action = [reply.tool, reply.params]
            actions.append([row["frame"], action])
            if action != row["action"]:
                fork = dict(
                    frame=row["frame"],
                    seconds=row["seconds"],
                    recorded=row["action"],
                    replayed=action,
                )
                break
            match += 1
        if trace["source"] == identity:
            assert fork is None
        data[archive.name] = dict(
            captured=len(trace["samples"]), matched=match, fork=fork, replies=actions
        )
    return dict(agent=identity, openings=data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="command", required=True)
    collect = subs.add_parser("capture")
    collect.add_argument("run", type=Path)
    collect.add_argument("output", type=Path)
    collect.add_argument("seconds", type=float)
    replay = subs.add_parser("play")
    replay.add_argument("runtime", type=Path)
    replay.add_argument("kit", type=Path)
    replay.add_argument("archives", type=Path, nargs="+")
    opts = p.parse_args()
    if opts.command == "capture":
        capture(opts.run, opts.output, opts.seconds)
    else:
        print(
            json.dumps(
                play(opts.runtime, opts.kit, opts.archives), separators=(",", ":")
            )
        )
