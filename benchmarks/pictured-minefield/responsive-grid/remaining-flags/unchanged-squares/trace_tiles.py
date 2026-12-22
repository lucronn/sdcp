"""Trace the actual tile classifier calls for a replay illustration, outside the CPU timing."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

from replay import stream


def trace(source, camera, cached):
    sys.path.insert(0, str(source.resolve()))
    import agent
    import minefield
    original_read = minefield.read_cells
    seen = None
    if cached:
        original_tile = minefield.read_tile

        def read_tile(tile, image, x, y, reader):
            index = player.grid.ys.index(y)*player.grid.width + player.grid.xs.index(x)
            seen.append(index)
            return original_tile(tile, image, x, y, reader)
        minefield.read_tile = read_tile
    else:
        original_raised = minefield.raised

        def raised(tile):
            if seen is not None:
                seen.append(len(seen))
            return original_raised(tile)
        minefield.raised = raised

    def read_cells(*args):
        nonlocal seen
        seen = []
        result = original_read(*args)
        calls.extend(seen)
        seen = None
        return result

    minefield.read_cells = read_cells
    player = minefield.Minefield()
    rows = []
    for obs, previous in stream(camera):
        calls = []
        reply = list(player.decide(obs, agent.slide_number))
        assert reply == previous
        rows.append({"frame": obs.frame, "jpeg": sha256(obs.image).hexdigest(), "reply": reply,
                     "read": calls})
    return rows


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("camera", type=Path)
    cli.add_argument("--original", type=Path)
    cli.add_argument("--candidate", type=Path)
    cli.add_argument("--single", type=Path)
    cli.add_argument("--cached", action="store_true")
    args = cli.parse_args()
    if args.single:
        result = trace(args.single, args.camera, args.cached)
    else:
        runs = []
        for src, flags in ((args.original, []), (args.candidate, ["--cached"])):
            runs.append(json.loads(subprocess.check_output([sys.executable, __file__, args.camera, "--single", src, *flags])))
        result = []
        for old, new in zip(*runs, strict=True):
            assert all(old[key] == new[key] for key in ("frame", "jpeg", "reply"))
            result.append({"frame": old["frame"], "jpeg": old["jpeg"], "reply": old["reply"],
                           "original": old["read"], "candidate": new["read"]})
    print(json.dumps(result, separators=(",", ":"), default=int))
