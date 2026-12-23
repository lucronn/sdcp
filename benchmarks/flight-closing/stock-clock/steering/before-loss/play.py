"""Reverse one movement reply in each registered practice game, outside the notebook."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch


STEERING = {"a": "d", "d": "a", "s": "w", "w": "s"}
COURSES = {
    "stock": (None, "63fabbab779d50d854a9fd2896a7c1b0b4ae00e84f517de40ce7e3062982ab9d"),
    "fresh": ("reserve-count-flight-b", "f66916a0ace98264561a9357f0b174eba4c7439cf1571331261932a324b06134"),
}


def reverse(reply):
    changed = deepcopy(reply)
    if changed["tool"] != "sequence":
        raise ValueError("The registered pictures used a movement sequence")
    for step in changed["params"]["steps"]:
        if "keys" in step:
            step["keys"] = [STEERING.get(key, key) for key in step["keys"]]
    if changed == reply:
        raise ValueError("The registered movement had no reversible keys")
    return changed


def play(stage, output, course):
    sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(stage / "source"), str(stage / "kit")]
    from capture import capture
    from practice_notebook import Observations

    salt, picture = COURSES[course]
    receive = Observations.receive
    interventions = []

    def receive_with_turn(observer, obs, reply, elapsed_ms):
        # The practice gateway passes this same reply to the organizer after receive returns.
        if sha256(obs["image"]).hexdigest() == picture:
            if interventions:
                raise RuntimeError("The registered picture appeared twice")
            changed = reverse(reply)
            interventions.append({"frame": obs["frame"], "image": picture, "original": deepcopy(reply), "changed": changed})
            reply["params"] = changed["params"]
        return receive(observer, obs, reply, elapsed_ms)

    with patch.object(Observations, "receive", receive_with_turn):
        capture(stage, output, 2, seed_salt=salt)
    (output / "intervention.json").write_text(json.dumps(interventions, indent=2) + "\n")
    if len(interventions) != 1:
        raise RuntimeError("The registered picture did not appear")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("course", choices=COURSES)
    args = parser.parse_args()
    play(args.stage.resolve(), args.output.resolve(), args.course)
