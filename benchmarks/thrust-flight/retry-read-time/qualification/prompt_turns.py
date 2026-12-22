"""Replay the packaged flight policy to identify which live replies included a retry check."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from assess import commands, p95, read, ROLES


def classify(source, games, results):
    sys.path.insert(0, str(source))
    import agent
    import thrust_flight

    output = {}
    totals = {role: {"read": [], "other": []} for role in ROLES}
    for case, measured in results["flights"]["courses"].items():
        marked = []
        folder = games / (case + "-candidate")
        shots = read(folder / "pictures.json")
        turns = commands(folder)
        policy = agent.UnfamiliarGame()
        for shot, row in zip(shots, turns, strict=True):
            frame = shot["frame"]
            assert frame == row["frame"]
            seen = SimpleNamespace(
                image=(folder / "pictures" / (shot["image"] + ".jpg")).read_bytes(),
                info=shots[0]["info"],
                held=shot["held"],
                elapsed_s=shot["seconds"],
                frame=frame,
                last_action=row["previous"],
            )
            with patch.object(
                thrust_flight, "pictured_retry", wraps=thrust_flight.pictured_retry
            ) as check:
                tool, params = policy.decide(seen)
            assert (tool, params) == (row["tool"], row["params"]), (case, frame)
            if check.called:
                assert check.call_count == 1
                marked.append(frame)
        output[case] = marked
        if measured["intact"]:
            inspected = set(marked)
            for role in ROLES:
                for row in commands(games / (case + "-" + role)):
                    if row["frame"] <= measured["through_frame"]:
                        group = "read" if row["frame"] in inspected else "other"
                        totals[role][group].append(row["relay_ms"])
    times = {
        role: {
            g: {"turns": len(v), "p95_ms": p95(v) if v else None}
            for g, v in groups.items()
        }
        for role, groups in totals.items()
    }
    return {
        "candidate_retry_check_frames": output,
        "live_first_life_times_on_matched_courses": times,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("source", "games", "results"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    print(
        json.dumps(
            classify(args.source.resolve(), args.games.resolve(), read(args.results)),
            indent=2,
        )
    )
