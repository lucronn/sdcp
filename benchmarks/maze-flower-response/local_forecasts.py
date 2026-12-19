"""Test the local, action-specific forecasts only on arrows the selected player actually issued."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from check_policy import replay
from survey import distance, response

HERE = Path(__file__).resolve().parent


def compare(runtime):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == ids["candidate_agent"]
    sys.path.insert(0, str(runtime))
    import agent

    results = {}
    for day in ("april","september"):
        path = HERE.parent / "maze-next-floor" / (day + "-control-repeat") / "run.json.gz"
        with gzip.open(path) as stream:
            rows = {r["frame"]:r for r in json.load(stream)["turns"]}
        offers = []
        def remember(memory, row, key):
            if len(memory.recent) < 3:
                return
            a, hold, current = tuple(memory.recent)[-3:]
            state = memory.context(a, hold, current)
            dest = memory.adjacent(current.player, key)
            if state is None or dest is None or current.board[dest] not in ".b":
                return
            signature, sign = memory.signature(state,key)
            predicted, visits = memory.history.get(signature,(None,{}))
            prior = [f for visit, f in visits.items() if visit != current.visit]
            if predicted is None or len(prior) < 2:
                return
            a, b = memory.axes[key]
            u, v = predicted
            v *= sign
            cell = state[-1] + u*a - v*b + 30*(u*b + v*a)
            # Record the forecast before exposing the following observation.
            offers.append((row["frame"], dest, cell, prior[:2]))
        replay(path,agent,remember)
        checks = []
        for frame,dest,forecast,prior in offers:
            actual = response(rows,frame)
            if actual is None:
                continue
            assert all(f+8 < frame for f in prior)
            checks.append(dict(frame=frame, flower=actual[2], player_destination=dest, predicted=forecast,
                               observed=actual[3], witnesses=prior))
        adjacent = [r for r in checks if distance(r["player_destination"],r["predicted"])==1]
        results[day] = dict(checked=len(checks), exact=sum(r["predicted"]==r["observed"] for r in checks),
                            adjacent_forecasts=len(adjacent),
                            actual_adjacencies=sum(distance(r["player_destination"],r["observed"])==1 for r in adjacent),
                            cases=checks)
    return results


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()),indent=2))
