"""Check one completed organizer game against the selected notebook on the same date."""

from hashlib import sha256
import json
from pathlib import Path
import sys

from outcome import verify

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "maze-next-floor"
sys.path.insert(0, str(PRIOR))
from compare import action, read_game

DATES = {"april": "2026-04-17", "july": "2026-07-23", "september": "2026-09-16"}


def score(day):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256((HERE / "response.patch").read_bytes()).hexdigest() == ids["patch"]
    control = (
        HERE / "july-control" if day == "july" else PRIOR / (day + "-control-repeat")
    )
    selected, before = read_game(
        control, DATES[day], ids["selected"], ids["selected_agent"]
    )
    trial, after = read_game(
        HERE / day, DATES[day], ids["candidate"], ids["candidate_agent"]
    )
    for field in ("seed", "opening", "opening_layout"):
        assert selected[field] == trial[field]
    baseline = {r["frame"]: r for r in before}
    candidate = {r["frame"]: r for r in after}
    common = sorted(baseline.keys() & candidate.keys())
    different_pictures = [
        f for f in common if baseline[f]["image_sha256"] != candidate[f]["image_sha256"]
    ]
    different_actions = [
        f for f in common if action(baseline[f]) != action(candidate[f])
    ]
    fields = (
        "notebook",
        "peak",
        "steps",
        "missing",
        "clean",
        "errors",
        "bad_receipts",
        "raw_score",
        "gateway_score",
    )
    return dict(
        date=DATES[day],
        seed=selected["seed"],
        opening=selected["opening"],
        selected={k: selected[k] for k in fields},
        trial={k: trial[k] for k in fields},
        difference=trial["peak"] - selected["peak"],
        trial_peak_pictures=[
            a["peak_picture"] for a in trial["attempts"] if a["peak"] == trial["peak"]
        ],
        shared_decision_frames=len(common),
        trial_only_frames=sorted(candidate.keys() - baseline.keys()),
        selected_only_frames=sorted(baseline.keys() - candidate.keys()),
        identical_pictures=len(common) - len(different_pictures),
        identical_controls=len(common) - len(different_actions),
        first_different_picture=different_pictures[0] if different_pictures else None,
        first_different_control=different_actions[0] if different_actions else None,
        choices=verify(HERE / day),
    )


if __name__ == "__main__":
    print(json.dumps(score(sys.argv[1]), indent=2))
