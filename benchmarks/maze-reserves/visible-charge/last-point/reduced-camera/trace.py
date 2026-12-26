"""Count actual decoder outputs in an untimed replay of the released or reduced reader."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import ExitStack
from hashlib import sha256

from replay import play


def trace(source, kit, camera, notebook, expected, destination, *, replay_output=None):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    import jpeg_rows

    frame = None
    counts = Counter()
    sizes = Counter()
    tiles = []
    original_step = agent.Agent.step

    def observe(self, obs, tools):
        nonlocal frame
        frame = obs.frame
        return original_step(self, obs, tools)

    def watch(name, original):
        def observed(*args, **kwargs):
            result = original(*args, **kwargs)
            if result is not None:
                counts[name] += 1
                if name == "_maze_tile":
                    sizes[name] += len(result)
                    tiles.append(dict(frame=frame, tile=args[1], sha256=sha256(result).hexdigest()))
                else:
                    width, height = result.size
                    sizes[name] += width * height * 3
            return result
        return observed

    with TemporaryDirectory() as temp, ExitStack() as stack:
        stack.enter_context(patch.object(agent.Agent, "step", observe))
        for name in ("read_rgb_source", "read_frame", "_maze_header", "_maze_tile"):
            method = getattr(jpeg_rows, name, None)
            if method is not None:
                stack.enter_context(patch.object(jpeg_rows, name, watch(name, method)))
        out = replay_output if replay_output is not None else Path(temp) / "clock"
        play(source, kit, camera, notebook, out)
        import gzip
        with gzip.open(out/"states.json.gz","rt") as live, gzip.open(expected/"states.json.gz","rt") as measured:
            if json.load(live) != json.load(measured):
                raise ValueError("Instrumented decisions differ from the timed run")
    record = dict(notebook=sha256(notebook.read_bytes()).hexdigest(), calls=dict(counts), bytes=dict(sizes),
                  total_rgb_bytes=sum(sizes.values()), exact_tiles=tiles)
    destination.write_text(json.dumps(record,indent=2)+"\n")
    return record


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for n in ("source","kit","camera","notebook","expected","destination"):
        cli.add_argument(n,type=Path)
    args=cli.parse_args()
    data=trace(*(p.resolve() for p in (args.source,args.kit,args.camera,args.notebook,args.expected,args.destination)))
    print(data["calls"], data["total_rgb_bytes"])
