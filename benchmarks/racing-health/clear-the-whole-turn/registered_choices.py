"""Check the new notebook on the three native pictures where staying on the stripe changed the race."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "visible-lookahead"))
from pair import inspect, read, save


def measure(recordings, players):
    sys.path[:0] = [str(players / "trial"), str(players / "kit")]
    import agent

    previous = HERE.parent / "preserve-stripe-ticks"
    sources = read(previous / "same-road.json")
    builds = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["trial"]["agent"]
    )
    result = {}
    for road, history in sources.items():
        race = recordings / "primary" / road / (road + "-trial")
        assert (
            read(race / "practice.json")["notebook_sha256"]
            == read(previous / "builds.json")["trial"]["notebook"]
        )
        entry = history["first_stripe_veto"]
        rows = inspect(race, "trial", replay_only=True, builds=builds)["choices"]
        (choice,) = [row for row in rows if row["frame"] == entry["frame"]]
        assert choice["image"] == entry["picture"]
        plan = entry["wider" if road == "open6" else "ordinary"]
        keys = ([], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowDown"])
        assert choice["choice"] == [
            "sequence",
            {"steps": agent.race_key_steps(keys[d] for d in plan)},
        ]
        result[road] = dict(
            frame=entry["frame"],
            picture=entry["picture"],
            planned=plan,
            returned=choice["choice"],
        )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recordings", type=Path)
    p.add_argument("players", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    result = measure(args.recordings.resolve(), args.players.resolve())
    if args.check:
        assert result == read(HERE / "registered-choices.json")
    else:
        save(HERE / "registered-choices.json", result)
    print([(road, row["frame"], row["planned"]) for road, row in result.items()])
