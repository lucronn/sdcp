"""Replay the complete maze navigator on the verified common prefix of two recordings."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def read(folder):
    with gzip.open(folder / "run.json.gz") as stream:
        return json.load(stream)["turns"]


def first(runtime, official, recording, control):
    sys.path[:0] = [str(runtime), str(official)]
    from agent import DungeonNavigator

    navigator = DungeonNavigator()
    source = read(recording)
    selected = read(control)
    ids = json.loads(Path(__file__).with_name("identity.json").read_bytes())
    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest()
        == ids["candidate_agent"]
    )
    with gzip.open(recording / "navigator.jsonl.gz") as stream:
        for i, (turn, expected, inputs) in enumerate(
            zip(source, selected, map(json.loads, stream))
        ):
            for k in ("frame", "image_sha256", "tool", "params"):
                assert turn[k] == expected[k], (
                    "Control recordings diverged before the candidate"
                )
            frame = inputs["frame"]
            assert frame == turn["frame"] == 4 * (i + 1)
            reading = inputs["resolved"]
            digest = turn["image_sha256"]
            if reading is None:
                image = (recording / "pictures" / (digest + ".jpg")).read_bytes()
                assert sha256(image).hexdigest() == digest
            else:
                navigator.last_image = image = digest.encode()
                navigator.last_scene = list(reading["cells"]), reading["hud"]
            obs = SimpleNamespace(
                frame=frame,
                info=inputs["info"],
                image=image,
                elapsed_s=inputs["elapsed_s"],
                last_action=turn.get("previous") or {},
            )
            action = navigator.step(obs, require_match=inputs["require_match"])
            if (action.tool, action.params) != (turn["tool"], turn["params"]):
                return dict(
                    frame=frame,
                    seconds=turn["seconds"],
                    previous_matching=i,
                    picture=digest,
                    selected=[turn["tool"], turn["params"]],
                    trial=[action.tool, action.params],
                )
    raise AssertionError("No changed action in the verified common prefix")


if __name__ == "__main__":
    print(json.dumps(first(*(Path(arg).resolve() for arg in sys.argv[1:])), indent=2))
