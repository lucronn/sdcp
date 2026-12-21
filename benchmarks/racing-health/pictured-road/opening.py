"""Swap the two briefs over both recorded opening pictures and ask for the first move."""

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent


def evaluate(player, sdk, role):
    sys.path[:0] = [str(player.resolve()), str(sdk.resolve())]
    import agent
    from gga.protocol import Observation, tools

    identities = json.loads((HERE / "identity.json").read_bytes())
    key = "parent_source" if role == "installed" else "trial_source"
    assert sha256((player / "agent.py").read_bytes()).hexdigest() == identities[key]
    cases = json.loads((HERE / "cases.json").read_bytes())
    outcomes = []
    for size in cases:
        with tarfile.open(HERE / (size + "-" + role) / "game.tar.gz") as archive:
            packet = json.load(archive.extractfile("pictures.json"))[0]
            row = json.loads(archive.extractfile("turns.jsonl").readline())
            def picture(key):
                blob = archive.extractfile("pictures/" + key + ".jpg").read()
                assert sha256(blob).hexdigest() == key
                return blob
            image = picture(packet["image"])
            frames = [(t, picture(key)) for t, key in packet["recent"]]
        for goal, controls in product(cases, repeat=2):
            info = {**packet["info"], "description": cases[goal]["description"],
                    "controls": cases[controls]["controls"]}
            obs = Observation(image=image, frames=frames, held=packet["held"], elapsed_s=row["seconds"],
                              info=info, last_action=row["previous"], frame=row["frame"])
            action = agent.Agent().step(obs, tools(info["width"], info["height"]))
            if size == goal == controls:
                assert (action.tool, action.params) == (row["tool"], row["params"])
            outcomes.append(dict(picture=size, goal=goal, controls=controls,
                                 tool=action.tool, params=action.params))
    return outcomes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("player", type=Path)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("role", choices=["installed", "trial"])
    args = parser.parse_args()
    print(json.dumps(evaluate(args.player, args.sdk, args.role), indent=2))
