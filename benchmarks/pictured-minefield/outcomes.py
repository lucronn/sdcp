"""Compare the registered release conditions against the six verified original games."""

import argparse
import json
from pathlib import Path

from verify import score

HERE = Path(__file__).resolve().parent


def outcomes():
    games = {}
    for board in "abc":
        games[board] = {}
        for role in ("release", "trial"):
            folder = HERE / (role + "-" + board)
            actual = score(folder)
            assert actual == json.loads((folder / "score.json").read_bytes())
            games[board][role] = actual
    assert len({pair["trial"]["seed"] for pair in games.values()}) == 3
    totals = {}
    for board, pair in games.items():
        release, trial = pair["release"], pair["trial"]
        assert release["seed"] == trial["seed"]
        # A readable, consistent board with all click outcomes identified as
        # numeric or empty cells supplies a visible, non-exploded final state.
        clean_finish = trial["final_constraints"] is not None and trial[
            "confirmed_reveals"
        ] == len(trial["clicks"])
        totals[board] = {
            "seed": trial["seed"],
            "release_open": release["most_readable_open"],
            "trial_open": trial["most_readable_open"],
            "opening_guesses": sum(c["opening"] for c in trial["clicks"]),
            "proved_clicks": trial["forced_reveals"],
            "clean_delivery": release["clean"] and trial["clean"],
            "all_later_clicks_proved": trial["after_opening_without_proof"] == 0,
            "all_visible_reveals": clean_finish,
            "verified_win": trial["remaining_proven_mines"],
            "final_provably_safe": trial["final_constraints"]["certain_safe"]
            if clean_finish
            else None,
        }
    held = [totals[b] for b in "bc"]
    return {
        "boards": totals,
        "fresh_picture_sequences_identical": games["b"]["trial"][
            "picture_sequence_sha256"
        ]
        == games["c"]["trial"]["picture_sequence_sha256"],
        "fresh_final_pictures_identical": games["b"]["trial"]["final_picture"]
        == games["c"]["trial"]["final_picture"],
        "qualified_for_release_checks": any(row["verified_win"] for row in held)
        and all(
            row["clean_delivery"]
            and row["all_later_clicks_proved"]
            and row["all_visible_reveals"]
            and row["trial_open"] > row["release_open"]
            for row in held
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = outcomes()
    dest = HERE / "outcomes.json"
    if args.record:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads(dest.read_bytes())
    print(json.dumps(result, indent=2))
