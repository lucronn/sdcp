"""Build measurement-only notebooks from the frozen Mac contestant."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

BASE = "924b496a2cd6aa87efec605bffd2b2672ea8414810a5b8a5ccc9f383a0da926a"
PULSES = [("Right",), ("Left",), ("Up",), ("Down",),
          ("Right", "Up"), ("Left", "Down"), ("Left", "Up"), ("Right", "Down")]


def build(notebook, output, reverse):
    assert sha256(notebook.read_bytes()).hexdigest() == BASE
    payload = json.loads(notebook.read_bytes())
    cell = next(c for c in payload["cells"] if c["id"] == "agent")
    code = "".join(cell["source"])
    origin = "            return race_action(obs, self.race_scroll)"
    assert code.count(origin) == 1
    schedule = [[f"Arrow{k}" for k in (p[::-1] if reverse else p)] for p in PULSES] * 3
    implementation = f"""            from gga.protocol import Action
            if obs.frame in (4, 8):
                return Action('press_key', {{'key': 'Space'}})
            pulses = {schedule!r}
            offset = obs.frame - 16
            if 0 <= offset < 12 * len(pulses) and offset % 12 == 0:
                return Action('sequence', {{'steps': [
                    {{'keys': pulses[offset // 12], 'duration_frames': 2}},
                    {{'keys': [], 'duration_frames': 0}},
                ]}})
            return Action('skip', {{}})"""
    cell["source"] = code.replace(origin, implementation).splitlines(keepends=True)
    output.write_text(json.dumps(payload, indent=1) + "\n")
    return sha256(output.read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    print(build(args.notebook, args.output, args.reverse))
