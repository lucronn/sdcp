"""Replay the frozen participant on the selected notebook's original decision history."""

from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def first_actions(runtime, official, archive):
    sys.path[:0] = [str(runtime), str(official), str(archive / "maze-retry-stairs")]
    import agent
    from replay import replay

    ids = json.loads((HERE / "identity.json").read_bytes())
    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest()
        == ids["candidate_agent"]
    )
    result = {}
    for day in ("april", "september", "july"):
        control = (
            archive / "maze-flower-response/july-control"
            if day == "july"
            else archive / "maze-next-floor" / (day + "-control-repeat")
        )
        if day == "july":
            donors = [control]
        elif day == "april":
            donors = [
                archive / "maze-flower-response/april",
                archive / "maze-flower-reserve/april",
            ]
        else:
            donors = [archive / "maze-flower-reserve/september"]
        result[day] = replay(agent.DungeonNavigator(), control, donors)
    return result


if __name__ == "__main__":
    print(
        json.dumps(first_actions(*(Path(s).resolve() for s in sys.argv[1:])), indent=2)
    )
