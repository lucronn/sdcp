"""Replay normal navigator routing from the actual participant's recorded optical readings."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def verify(runtime, folder):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest()
        == ids["candidate_agent"]
    )
    sys.path.insert(0, str(runtime))
    from agent import DungeonNavigator

    with gzip.open(folder / "run.json.gz") as fp:
        game = json.load(fp)
    with gzip.open(folder / "navigator.jsonl.gz") as fp:
        observed = list(map(json.loads, fp))
    pilot = DungeonNavigator()
    previous_elapsed = -1
    supplied = exceptions = 0
    for turn, row in zip(game["turns"], observed, strict=True):
        assert (
            row["frame"] == turn["frame"]
            and abs(row["elapsed_s"] - turn["seconds"]) < 0.001
        )
        assert (row["tool"], row["params"]) == (turn["tool"], turn["params"])
        assert previous_elapsed < row["elapsed_s"]
        previous_elapsed = row["elapsed_s"]
        reading = row["resolved"]
        if reading is not None:
            # The live callback is after picture decoding and terrain correction.
            # Feed its actual values to routing, including partial title and end HUDs.
            image = turn["image_sha256"].encode()
            pilot.last_image = image
            pilot.last_scene = list(reading["cells"]), reading["hud"]
            supplied += 1
        else:
            image = (folder / "pictures" / (turn["image_sha256"] + ".jpg")).read_bytes()
            assert sha256(image).hexdigest() == turn["image_sha256"]
        obs = SimpleNamespace(
            frame=row["frame"],
            elapsed_s=row["elapsed_s"],
            info=row["info"],
            image=image,
            last_action=turn.get("previous") or {},
        )
        action = pilot.step(obs, require_match=row["require_match"])
        assert (action.tool, action.params) == (turn["tool"], turn["params"]), (
            row["frame"],
            action,
            turn["params"],
        )
        if reading:
            assert pilot.room_memory.reserves.target == reading["reserve"], row["frame"]
        exceptions = max(exceptions, len(pilot.room_memory.arrivals.reserve_attempts))
    return dict(
        decisions=len(observed),
        supplied_optical_readings=supplied,
        direct_jpegs=len(observed) - supplied,
        matched_issued_actions=len(observed),
        max_recorded_reserve_trials=exceptions,
    )


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
