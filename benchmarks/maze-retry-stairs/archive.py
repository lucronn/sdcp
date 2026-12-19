"""Recalculate the pictured outcome of every archived stair opportunity."""

import json
from pathlib import Path

from survey import HERE, game, verify_windows


def check():
    opportunities = json.loads((HERE / "opportunities.json").read_bytes())
    root = HERE.parent
    controls = {
        "april": root / "maze-next-floor/april-control-repeat",
        "september": root / "maze-next-floor/september-control-repeat",
        "july": root / "maze-flower-response/july-control",
    }
    first = json.loads((HERE / "mac-first.json").read_bytes())
    assert first == json.loads((HERE / "linux-first.json").read_bytes())
    summary = {}
    for day, folder in controls.items():
        study = opportunities[day]
        cases = [
            {k: v for k, v in c.items() if k != "actual"} for c in study["verified"]
        ] + study["unverified"]
        rows = game(folder)["turns"]
        rebuilt = verify_windows(rows, cases)
        assert (
            rebuilt["verified"] == study["verified"]
            and rebuilt["unverified"] == study["unverified"]
        )
        frame = first[day]["first_changed"]
        chosen = next(r for r in rows if r["frame"] == frame)
        assert chosen["image_sha256"] == first[day]["picture"] and (
            chosen["tool"],
            chosen["params"],
        ) == ("skip", {})
        initial = min(study["verified"], key=lambda case: case["frame"])
        assert (
            first[day]["replayed"] == ["press_key", {"key": initial["second"]}]
            and initial["frame"] + 4 == frame
        )
        summary[day] = dict(
            replayed=study["replay"]["matched"],
            pictured_crossings=len(rebuilt["verified"]),
            incomplete_crossings=len(rebuilt["unverified"]),
            duration_frames=sorted(
                {c["actual"]["duration_frames"] for c in rebuilt["verified"]}
            ),
            first_changed=frame,
        )
    return summary


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
