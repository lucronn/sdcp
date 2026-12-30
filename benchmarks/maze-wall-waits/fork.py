"""Locate the first changed request on a verified, previously recorded maze game."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def check(args):
    bench = args.benchmarks
    opening = run_path(str(bench / "round-entry/single-opening/opening.py"))
    opening["installed"](args)
    sys.path.insert(0, str(bench / "maze-flower-approach/shared-arrow/ten-minutes"))
    import agent
    from camera_stream import frames
    from gga.protocol import Observation, tools

    report = json.loads(args.report.read_bytes())
    assert report["replayed"] == report["pictures"] == 2999
    assert report["missing"] == report["errors"] == report["refused"] == report["dropped"] == 0
    for name in ("decisions.zst", "turns.jsonl", "practice.json"):
        assert digest(args.recording / name) == report["files"][name]
    rows = list(map(json.loads, (args.recording / "turns.jsonl").read_bytes().splitlines()))
    assert len(rows) == report["replayed"]
    registry = json.loads((args.kit / "games.json").read_bytes())["games"]["blarglike"]
    info = {key: registry[key] for key in ("description", "controls", "title", "genre")}
    info.update(game_id="blarglike", width=1600, height=1000, fps=20, grid_frames=4)
    player = agent.Agent()
    catalog = tools(1600, 1000)
    changed = None
    for i, (row, jpeg) in enumerate(frames(args.recording / "decisions.zst", rows)):
        if changed:
            continue  # Finish checking the JPEG stream. Later inputs are specific to the old player.
        assert row["frame"] == 4 * (i + 1)
        info["remaining_s"] = round(600 - row["seconds"], 2)
        obs = Observation(image=jpeg, frame=row["frame"], elapsed_s=row["seconds"],
                          last_action=row["previous"], info=info)
        reply = player.step(obs, catalog)
        assert not reply.meta.get("error")
        if (reply.tool, reply.params) != (row["tool"], row["params"]):
            changed = dict(same=i, frame=row["frame"], image=row["image_sha256"],
                           original=[row["tool"], row["params"]], candidate=[reply.tool, reply.params])
    assert changed
    return dict(source=report["notebook"], notebook=args.pin, report=digest(args.report), first=changed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build", "recording", "report"):
        cli.add_argument(key, type=lambda name: Path(name).resolve())
    cli.add_argument("pin")
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    print(json.dumps(check(cli.parse_args()), indent=2))
