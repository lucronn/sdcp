"""Build a measurement notebook that restarts a finished race from its pictured menu."""

import argparse
from hashlib import sha256
import inspect
import json
from pathlib import Path

from probe import BASE


def pulse(index, reverse):
    lap, within = divmod(index, 16)
    group, corner = divmod(within, 4)
    modes = ("single", "together", "scheduled", "split")
    mode = modes[(group + corner + lap) % 4]
    pair = (("Right", "Up"), ("Left", "Down"), ("Left", "Up"), ("Right", "Down"))[
        corner
    ]
    keys = ["Arrow" + key for key in (tuple(reversed(pair)) if reverse else pair)]
    if mode == "single":
        keys = ["Arrow" + ("Right", "Left", "Up", "Down")[corner]]
    return mode, keys


def measure_step(agent, obs, reverse):
    from gga.protocol import Action

    if not hasattr(agent, "pulse_index"):
        agent.pulse_index = 0
        agent.next_pulse = 16
        agent.pending_pulse = None
    image = track_image(obs.image)
    if image is None:
        return Action("skip", {})
    blue = race_colors(image).menu_blue
    if blue.crop((30, 8, 226, 50)).histogram()[255] > 500:
        agent.pending_pulse = None
        agent.next_pulse = max(agent.next_pulse, obs.frame + 12)
        return Action("press_key", {"key": "Space"})

    def sequence(steps):
        return Action(
            "sequence",
            {
                "steps": [{"keys": keys, "duration_frames": 2} for keys in steps]
                + [{"keys": [], "duration_frames": 0}]
            },
        )

    if agent.pending_pulse:
        due, key = agent.pending_pulse
        agent.pending_pulse = None
        if obs.frame == due:
            return sequence([[key]])
    if obs.frame < agent.next_pulse:
        return Action("skip", {})
    mode, keys = pulse(agent.pulse_index, reverse)
    agent.pulse_index += 1
    agent.next_pulse = obs.frame + 16
    if mode == "scheduled":
        return sequence([[key] for key in keys])
    if mode == "split":
        agent.pending_pulse = obs.frame + 4, keys[1]
        return sequence([[keys[0]]])
    return sequence([keys])


def build(book, output, reverse):
    assert sha256(book.read_bytes()).hexdigest() == BASE
    payload = json.loads(book.read_bytes())
    cell = next(c for c in payload["cells"] if c["id"] == "agent")
    code = "".join(cell["source"])
    target = "            return race_action(obs, self.race_scroll)"
    assert code.count(target) == code.count("class Agent:") == 1
    functions = inspect.getsource(pulse) + "\n" + inspect.getsource(measure_step)
    code = code.replace("class Agent:", functions + "\n\nclass Agent:")
    code = code.replace(
        target, f"            return measure_step(self, obs, {reverse})"
    )
    cell["source"] = code.splitlines(keepends=True)
    output.write_text(json.dumps(payload, indent=1) + "\n")
    return sha256(output.read_bytes()).hexdigest()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("book", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--reverse", action="store_true")
    args = cli.parse_args()
    print(build(args.book, args.output, args.reverse))
