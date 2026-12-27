"""Grade the first paired full race and three public starter controls."""
from pathlib import Path
import json
import sys

from full_course import DAY
from race import BASE, HERE

GAMES = ("off_line", "blarglike", "cavebots", "asteroid_capitalist")


def read_pair(root, game, role):
    path, = root.rglob(f"{role}-{game}.json")
    record = json.loads(path.read_bytes())
    audit = json.loads(path.with_suffix(".audit.json").read_bytes())
    pins = json.loads(((BASE if role == "selected" else HERE)/"package.json").read_bytes())
    for item in (record, audit):
        assert (item["role"], item["game"], item["notebook"]) == (role, game, pins["notebook"])
    assert record["day"] == DAY and record["actions_sha256"] == audit["actions_sha256"]
    assert record["decisions"] == audit["decisions"]
    return record, audit


def compare(root):
    games = {}
    for game in GAMES:
        old, left = read_pair(root, game, "selected")
        new, right = read_pair(root, game, "trial")
        assert old["seed"] == new["seed"]
        seconds = 600 if game == "off_line" else 30
        expected = seconds * 5 - 1
        complete = all(
            audit["clean_clock"] and run["seconds"] == seconds and run["decisions"] == expected
            and run["receipts"] == audit["confirmed_receipts"] == expected - 1
            and not any(run[key] for key in ("errors", "refused", "dropped", "missed"))
            for run, audit in ((old, left), (new, right))
        )
        card = {
            "complete": complete, "decisions": [old["decisions"], new["decisions"]],
            "scores": [old["peak"], new["peak"]],
            "same_recorded_controls": old["actions_sha256"] == new["actions_sha256"],
            "same_decision_pictures": left["decision_images_sha256"] == right["decision_images_sha256"],
        }
        if game == "off_line":
            a, b = old["race"], new["race"]
            assert a["opening"] == b["opening"] and a["course"] is None and b["course"] is None
            points = [r["score"]["value"] for r in (a, b)]
            crashes = [len(r["crash_scores"]) for r in (a, b)]
            corroborated = all(record["race"]["agrees_with_recorded_game"] for record in (left, right))
            card.update(
                points=points, crashes=crashes, stripe_frames=[r["stripe"].get("green", 0) for r in (a, b)],
                corroborated=corroborated,
                passed=complete and corroborated and points[1] >= points[0] and crashes[1] <= crashes[0],
            )
        else:
            fields = ("game", "value", "unit", "evidence", "lower_bound")
            card["same_score"] = (
                old["peak"]["value"] is not None and bool(old["peak"]["unit"])
                and all(old["peak"][k] == new["peak"][k] for k in fields)
                and old["organizer_output"] == new["organizer_output"] and old["raw"] == new["raw"]
            )
            card["passed"] = complete and card["same_score"] and card["same_recorded_controls"]
        games[game] = card
    return {"games": games, "qualified": all(r["passed"] for r in games.values())}


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2))
