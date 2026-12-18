"""Join the fresh gateway clocks and compare original picture and input histories."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "decision-timing/rpc-boundaries"))
from join_trace import join


def packed(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def action(row):
    return row.get("action") or [row["tool"], row["params"]]


def key(row):
    return row.get("sha256") or row["image_sha256"]


def brief(row):
    result = dict(
        frame=row["frame"], total_ms=row["total_ms"], missing=row["missing_after"]
    )
    stages = sorted(row["milliseconds"], key=row["milliseconds"].get, reverse=True)
    result["longest_intervals"] = [
        dict(
            name=name,
            wall_ms=row["milliseconds"][name],
            thread_cpu_ms=row["same_thread_cpu_ms"].get(name),
        )
        for name in stages[:3]
    ]
    return result


def trace(name, game, expected, target, baseline):
    data = packed(HERE / "timings" / (name + ".json.gz"))
    r = data["receipt"]
    assert r["game"] == game and r["game_s"] == 30 and r["notebook_sha256"] == expected
    assert not any(
        r[k] for k in ("agent_errors", "refused", "dropped", "wall_capped_s")
    )
    evidence = join(data)
    turns = data["turns"]
    clocks = evidence["rows"]
    old = [t for t in baseline if t["frame"] <= target]
    actual = [t for t in turns if t["frame"] <= target]
    same_prefix = [(t["frame"], key(t), action(t)) for t in actual] == [
        (t["frame"], key(t), action(t)) for t in old
    ]
    target_row = next((t for t in turns if t["frame"] == target), None)
    clock = next((t for t in clocks if t["frame"] == target), None)
    sample = next(t for t in baseline if t["frame"] == target)
    result = dict(
        decisions=len(turns),
        missing=evidence["missing"],
        identical_prefix=same_prefix,
        same_target_image=target_row is not None and key(target_row) == key(sample),
        same_target_action=target_row is not None
        and action(target_row) == action(sample),
        target=None if clock is None else brief(clock),
        target_round_trip_ms=None if target_row is None else target_row["relay_ms"],
        delayed=[brief(t) for t in clocks if t["missing_after"]],
        maximum=brief(max(clocks, key=lambda r: r["total_ms"])),
    )
    if name == "flight-trial" and target_row:
        jpeg = HERE / "timings" / (key(target_row) + ".jpg")
        assert sha256(jpeg.read_bytes()).hexdigest() == key(target_row)
        result["original_picture"] = jpeg.name
    return result


def main():
    identity = json.loads((HERE / "identity.json").read_bytes())
    staged = packed(HERE / "circuits/linux-staged.json.gz")
    maze = staged["games"]["blarglike"]["turns"]
    flight = staged["games"]["asteroid_capitalist"]["turns"]
    prior = packed(ROOT / "maze-pickup-text/standing-text/linux-installed.json.gz")
    first = prior["turns"][0]
    new = maze[0]
    clock = prior["timings"][0]
    assert (
        prior["selected"] == identity["selected"]
        and staged["notebook"] == identity["candidate"]
    )
    assert (
        first["frame"] == clock["frame"] == new["frame"] == 4
        and key(first) == key(new)
        and action(first) == action(new)
    )
    assert maze[1]["frame"] == prior["turns"][1]["frame"] == 12
    first_maze = dict(
        sha256=key(first),
        action=action(first),
        selected_round_trip_ms=clock["relay_ms"],
        selected_agent_ms=round(clock["agent_wall_ns"] / 1e6, 3),
        trial_round_trip_ms=new["relay_ms"],
        trial_agent_ms=round(new["agent_wall_ns"] / 1e6, 3),
        missing_in_both=[8],
    )
    flight_index = next(i for i, t in enumerate(flight) if t["frame"] == 12)
    third = flight[flight_index]
    next_turn = flight[flight_index + 1]
    archives = {}
    for study in ("maze-adjacent-batteries", "maze-exact-reuse"):
        previous = packed(ROOT / study / "linux-circuit.json.gz")["games"][
            "asteroid_capitalist"
        ]["turns"]
        common = [(t["frame"], key(t), action(t)) for t in previous if t["frame"] <= 12]
        assert common == [
            (t["frame"], key(t), action(t)) for t in flight if t["frame"] <= 12
        ]
        archives[study] = next(t["relay_ms"] for t in previous if t["frame"] == 12)
    first_flight = dict(
        sha256=key(third),
        action=action(third),
        round_trip_ms=third["relay_ms"],
        agent_ms=round(third["agent_wall_ns"] / 1e6, 3),
        missing=list(range(16, next_turn["frame"], 4)),
        prior_round_trips_ms=archives,
    )
    runs = {}
    for name, game, expected, target, baseline in [
        ("opening-selected", "blarglike", identity["selected"], 4, maze),
        ("opening-trial", "blarglike", identity["candidate"], 4, maze),
        ("flight-trial", "asteroid_capitalist", identity["candidate"], 12, flight),
    ]:
        runs[name] = trace(name, game, expected, target, baseline)
    print(
        json.dumps(
            dict(staged_maze=first_maze, staged_flight=first_flight, repeats=runs),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
