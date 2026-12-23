"""Time complete flight choices on the same 599 recorded JPEGs on one machine."""

from argparse import ArgumentParser
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import thread_time_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyze import photo, read, turns
from fixed import load_player


def measure(root, game):
    sys.path.insert(0, str(root / "released/source"))
    identity = read(root / "identity.json")
    info = {"game_id": "asteroid_capitalist"}
    rows = turns(game)
    assert len(rows) == 599 and read(game / "practice.json")["practice_seed_salt"] == "reserve-count-flight-b"
    raw = [photo(game / "decision-pictures", row["image_sha256"]) for row in rows]
    players = {name: load_player(root, name, identity) for name in identity}

    def timed(name):
        player = players[name]
        player.reset_flight()
        clocks = []
        for i, frame in enumerate(raw):
            start = thread_time_ns()
            player.choose(frame, info, consecutive=i > 0)
            clocks.append(thread_time_ns() - start)
        return clocks

    for arm in players:
        timed(arm)
    samples = []
    for i in range(6):
        order = ("clearance", "released") if i % 2 else ("released", "clearance")
        samples.append({arm: timed(arm) for arm in order})

    def times(name):
        clocks = sorted(n for pair in samples for n in pair[name])
        return {
            "median_ms": round(median(clocks) / 1e6, 4),
            "p95_ms": round(clocks[(95 * len(clocks) + 99) // 100 - 1] / 1e6, 4),
        }

    return {
        "platform": platform.system(),
        "arch": platform.machine(),
        "python": platform.python_version(),
        "scope": "Current JPEG to normal flight choice, on the calling thread. Excludes queued decoding, organizer and rendering.",
        "seed": read(game / "practice.json")["seed"],
        "pictures": len(raw),
        "pairs": len(samples),
        "timed_calls_per_arm": len(raw) * len(samples),
        "milliseconds": {arm: times(arm) for arm in players},
        "batch_cpu_ms": [
            {arm: round(sum(values) / 1e6, 4) for arm, values in pair.items()} for pair in samples
        ],
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("game", type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.stage.resolve(), args.game.resolve()), indent=2))
