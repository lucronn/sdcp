"""Distinguish on-time decisions, their recent pictures, and pictures delivered later as history."""

from argparse import ArgumentParser
import json
from pathlib import Path


def inspect(root):
    practice = json.loads((root / "practice.json").read_bytes())
    native = json.loads((root / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ]
    entries = practice.get("episodes", [practice])
    result = {}
    for episode, game in zip(entries, native, strict=True):
        name = episode["game"]
        assert name == game["game_id"]
        folder = root / episode.get("evidence_directory", ".")
        camera = json.loads((folder / "pictures.json").read_bytes())
        context = [
            json.loads(line)
            for line in (folder / "camera-requests.jsonl").read_bytes().splitlines()
        ]
        first = camera[0]["info"]
        fps, grid = first["fps"], first["grid_frames"]
        expected_turns = set(range(grid, round(episode["game_s"] * fps), grid))
        expected_frames = set(range(1, max(expected_turns) + 1))
        ticks = set()
        recent, older, combined = {}, {}, {}
        history_deliveries = []
        queued_keys = 0
        for p, c in zip(camera, context, strict=True):
            decision = p["frame"]
            assert decision == c["frame"] and decision not in ticks
            ticks.add(decision)
            program = c["fields"]["program"]
            queued_keys += any(
                step["keys"]
                and step["end_frame"] > decision
                and step["start_frame"] < decision + grid
                for step in program
            )
            if c["history"]:
                history_deliveries.append(
                    dict(
                        at_decision=decision,
                        frames=[round(t * fps) for t, _ in c["history"]],
                    )
                )
            for strip, source in ((p["recent"], recent), (c["history"], older)):
                for seconds, key in strip:
                    tick = round(seconds * fps)
                    assert 0 < tick <= decision and abs(seconds * fps - tick) < 0.0001
                    if tick in combined and combined[tick] != key:
                        raise ValueError(f"Two camera files for {name} frame {tick}")
                    source[tick] = combined[tick] = key
        assert len(ticks) == episode["steps"] == game["steps"]
        result[name] = dict(
            seed=game["seed"],
            seconds=game["elapsed_s"],
            drawn=game["picture_stats"]["drawn"],
            decisions=len(ticks),
            missing_decisions=sorted(expected_turns - ticks),
            recent=len(recent),
            history_only=sorted(older.keys() - recent.keys()),
            unique_frames=len(combined),
            missing_camera_frames=sorted(expected_frames - combined.keys()),
            history_deliveries=history_deliveries,
            decisions_with_queued_keys=queued_keys,
            organizer_status=game["status"],
            action_errors=game["action_errors"],
            refused=episode["refused"],
            dropped=episode["dropped"],
            gap_receipts=episode["decision_grid"]["gap_receipts"],
        )
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("camera", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    a.output.write_text(json.dumps(inspect(a.camera), indent=2) + "\n")
