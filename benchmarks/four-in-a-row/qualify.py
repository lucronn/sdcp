"""Recheck both registered games and the offline transfer pair from their retained cameras."""

from argparse import ArgumentParser
import json
from pathlib import Path
from review import HERE, read, review

CASES = ("development", "transfer", "offline")
ROLES = ("control", "trial")


def complete(row):
    return (
        row["replies"] == 149
        and row["drawn"] == 600
        and row["seconds"] == 30
        and not row["missing_frames"]
        and not any(row["errors"].values())
        and row["organizer_status"] == "ok"
        and not row["organizer_errors"]
    )


def measure(originals):
    notebooks = read(HERE / "notebooks.json")
    games = {}
    checks = {}
    for case in CASES:
        for role in ROLES:
            key = f"{case}-{role}"
            row = review(
                originals / key, "development" if case == "development" else "transfer"
            )
            if any(notebooks[role][k] != row[k] for k in ("agent", "notebook")):
                raise ValueError("The notebook identity changed")
            games[key] = row
        base, trial = [games[f"{case}-{r}"] for r in ROLES]
        if base["seed"] != trial["seed"] or base["opening"] != trial["opening"]:
            raise ValueError(f"The opening or seed changed in {case}")
        checks[case] = {
            "complete_clocks": complete(base) and complete(trial),
            "legal_round": trial["outcome"] != "unfinished"
            and trial["confirmed_clicks"] == trial["player_drops"]
            and trial["confirmed_clicks"] == trial["tools"].get("click", 0)
            and not trial["unresolved"],
            "trial_outcome": trial["outcome"],
        }
    working = [checks[k] for k in ("development", "offline")]
    qualified = all(
        k["complete_clocks"]
        and k["legal_round"]
        and k["trial_outcome"] in ("player win", "tie")
        for k in working
    ) and any(k["trial_outcome"] == "player win" for k in working)
    return games, dict(
        cases=checks,
        eligible_for_stock=qualified,
        control_release=notebooks["control"]["release"],
        trial_release=notebooks["trial"]["release"],
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    games, decision = measure(args.originals)
    for name, result in [("games.json", games), ("qualification.json", decision)]:
        path = HERE / name
        if args.write:
            path.write_text(json.dumps(result, indent=2) + "\n")
        elif read(path) != result:
            raise ValueError(f"Reconstruction differs from {name}")
    print(json.dumps(decision, indent=2))
