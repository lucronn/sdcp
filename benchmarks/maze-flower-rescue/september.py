"""Check whether a pinned notebook reproduces every issued control in a September game."""

from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def verify(runtime, official, archive, role):
    assert role in ("selected", "candidate")
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest() == ids[role + "_agent"]
    )
    sys.path[:0] = [str(runtime), str(official), str(archive / "maze-retry-stairs")]
    import agent
    from replay import game, replay_turns

    parent = archive / "maze-flower-response"
    source = parent / "september"
    reference = json.loads((parent / "identity.json").read_bytes())
    record = game(source)
    facts = record["practice"]
    assert record["served"] == facts["notebook_sha256"] == reference["candidate"]
    assert facts["source_sha256"] == reference["candidate_agent"]
    assert (facts["practice_date"], facts["game"], facts["game_s"]) == (
        "2026-09-16",
        "blarglike",
        600,
    )
    [receipt] = record["official"]
    assert (
        receipt["seed"] == facts["seed"]
        and receipt["steps"] == len(record["turns"]) == facts["steps"]
    )
    assert receipt["status"] == "ok" and receipt["elapsed_s"] == 600
    frames = {r["frame"] for r in record["turns"]}
    scheduled = set(range(4, 12000, 4))
    assert len(frames) == len(record["turns"]) and frames <= scheduled
    result = replay_turns(agent.DungeonNavigator(), record["turns"], [source])
    return dict(
        role=role,
        agent=ids[role + "_agent"],
        original_notebook=reference["candidate"],
        seed=facts["seed"],
        scheduled=len(scheduled),
        delivered=len(frames),
        missing=sorted(scheduled - frames),
        result=result,
    )


if __name__ == "__main__":
    runtime, official, archive = (Path(s).resolve() for s in sys.argv[1:4])
    print(json.dumps(verify(runtime, official, archive, sys.argv[4]), indent=2))
