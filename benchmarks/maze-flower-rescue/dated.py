"""Verify a full dated maze run and compare its pictures and issued keys with the selected run."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-next-floor"))
from compare import action, read_game

DATES = {"april": ("2026-04-17", 352), "september": ("2026-09-16", 1504), "july": ("2026-07-23", 3578)}


def read_pair(name, folder, candidate_identity=None):
    ids = json.loads((HERE / "identity.json").read_bytes())
    entrant = json.loads(candidate_identity.read_bytes()) if candidate_identity is not None else ids
    day, minimum = DATES[name]
    selected = (HERE.parent / "maze-flower-response/july-control" if name == "july"
                else HERE.parent / "maze-next-floor" / (name + "-control-repeat"))
    parent, previous = read_game(selected, day, ids["selected"], ids["selected_agent"])
    trial, played = read_game(folder, day, entrant["candidate"], entrant["candidate_agent"])
    assert parent["peak"] == (minimum - 1 if name == "july" else minimum)
    return compare_games(day, minimum, parent, previous, trial, played)


def compare_games(day, minimum, parent, previous, trial, played):
    assert (parent["seed"], parent["opening_layout"]) == (trial["seed"], trial["opening_layout"])
    old = {r["frame"]: r for r in previous}
    new = {r["frame"]: r for r in played}
    grid = range(4, 12000, 4)
    same_pictures = same_keys = common = prefix = 0
    first_difference = None
    for frame in grid:
        a, b = old.get(frame), new.get(frame)
        if a is None or b is None:
            if first_difference is None:
                first_difference = dict(frame=frame, selected_received=a is not None, trial_received=b is not None)
            continue
        same_picture = a["image_sha256"] == b["image_sha256"]
        same_key = action(a) == action(b)
        common += 1
        same_pictures += same_picture
        same_keys += same_key
        if first_difference is None:
            if same_picture and same_key:
                prefix += 1
            else:
                first_difference = dict(frame=frame, same_picture=same_picture, selected=action(a), trial=action(b))

    def receipt(summary, turns):
        frames = {r["frame"] for r in turns}
        peak_attempt = max(summary["attempts"], key=lambda attempt: attempt["peak"])
        return dict(notebook=summary["notebook"], points=summary["peak"], floor=peak_attempt["peak_floor"],
                    food=peak_attempt["peak_nutrients"], peak_picture=peak_attempt["peak_picture"],
                    delivered=summary["steps"], missing=[f for f in grid if f not in frames],
                    bad_receipts=summary["bad_receipts"], errors=summary["errors"], clean=summary["clean"])

    return dict(date=day, seed=trial["seed"], opening_layout=trial["opening_layout"],
                minimum=minimum, selected=receipt(parent, previous), trial=receipt(trial, played),
                common_frames=common, same_picture_at_frame=same_pictures, same_action_at_frame=same_keys,
                identical_starting_pictures_and_actions=prefix, first_difference=first_difference,
                passed_score=trial["peak"] >= minimum,
                passed_score_and_delivery=trial["peak"] >= minimum and trial["clean"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=DATES)
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--candidate-identity", type=Path, help="Frozen notebook and agent identity for this trial.")
    args = parser.parse_args()
    print(json.dumps(read_pair(args.name, args.folder or HERE / args.name, args.candidate_identity), indent=2))
