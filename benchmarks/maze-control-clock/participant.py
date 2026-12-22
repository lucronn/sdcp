"""Test participant. Play an observed control only over its original decision picture."""
from hashlib import sha256
import json
from pathlib import Path

from gga.protocol import Action


class Agent:
    def __init__(self):
        self.tape = json.loads(Path(__file__).with_name("maze-tape.json").read_bytes())
        self.next_index = 0

    def step(self, obs, tools):
        row = self.tape[self.next_index]
        if obs.frame != row["frame"] or sha256(obs.image).hexdigest() != row["image"]:
            raise ValueError(f"Playback diverged at organizer frame {obs.frame}")
        self.next_index += 1
        return Action(row["tool"], row["params"])
