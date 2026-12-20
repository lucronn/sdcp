"""Identify the actual native filter inputs during a second, untimed participant replay."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from weakref import WeakKeyDictionary

from timing import replay


def record(runtime, official, capture, identity):
    sys.path[:0] = [str(runtime.resolve()), str(official.resolve())]
    import agent
    import jpeg_rows

    step = agent.Agent.step
    read = jpeg_rows.MazeBoardFilter.read
    known = WeakKeyDictionary()
    calls = []
    current = None

    def observe(player, obs, tools):
        nonlocal current
        current = [obs.frame, sha256(obs.image).hexdigest()]
        return step(player, obs, tools)

    def track(reader, frame):
        previous = known[reader.previous] if reader.previous is not None else None
        image = read(reader, frame)
        assert image is not None and reader.previous is frame
        known[frame] = current
        calls.append(dict(current=current, previous=previous))
        return image

    agent.Agent.step = observe
    jpeg_rows.MazeBoardFilter.read = track
    try:
        run = replay("candidate", runtime, official, capture, identity)
    finally:
        agent.Agent.step = step
        jpeg_rows.MazeBoardFilter.read = read
    return dict(actions_sha256=run["actions_sha256"], calls=calls)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "official", "capture", "identity"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(record(args.runtime, args.official, args.capture,
                            json.loads(args.identity.read_bytes())), indent=2))
