"""Check the pictured pickup target, replay consistency and all four public practice outcomes."""

import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def check():
    def read(name):
        return json.loads((HERE / name).read_bytes())

    ids = read("early-identity.json")
    trials = read("timed-games.json")
    previous = read("games.json")
    replays = read("decisions.json")
    circuits = read("circuits.json")
    criteria = {}
    hosts = {}
    assert trials.keys() == {"a", "b", "steer", "fresh"} and circuits.keys() == {
        "mac",
        "linux",
    }
    criteria["four_boards_gained_at_least_three_food_and_grew_longer"] = all(
        p["early"]["pickups"] - p["control"]["pickups"] >= 3
        and p["early"]["maximum_body"] > p["control"]["maximum_body"]
        for p in trials.values()
    )
    criteria["every_external_turn_received_and_replayed"] = all(
        game["scheduled"]
        == game["turns"]
        == replays[f"{role}-{layout}"]["original"]
        == 299
        and game["pictures"] == 1196
        for group in (previous, trials)
        for layout, pair in group.items()
        for role, game in pair.items()
    )
    criteria["same_turns_after_recoloring"] = all(
        replays[f"early-{k}"]["recolored"] == 299 for k in trials
    )
    metrics = {
        "off_line": "points",
        "blarglike": "points",
        "cavebots": "paid_buildings",
        "asteroid_capitalist": "dollars",
    }
    for host, records in circuits.items():
        base, early = records["control"], records["early"]
        assert (
            base["served"]["notebook"],
            early["served"]["notebook"],
            early["served"]["agent"],
            early["served"]["growing_trail"],
        ) == (ids["parent"], ids["candidate"], ids["agent"], ids["module"])
        assert base["served"]["paddle"] == early["served"]["paddle"]
        counts = {}
        for role in ("trial", "early"):
            log = (HERE / "suites" / f"{host}-{role}.txt").read_text()
            match = re.search(r"^Ran (\d+) tests in [\d.]+s\s+OK\s*\Z", log, re.M)
            assert match
            counts[role] = int(match[1])
        criteria[f"{host}_project_tests_passed"] = min(counts.values()) >= 350
        main = {}
        for game, metric in metrics.items():
            a, b = base["games"][game], early["games"][game]
            assert a["seed"] == b["seed"] and not any(
                b[k] for k in ("refused", "errors", "dropped")
            )
            main[game] = dict(
                measure=metric,
                control=a["outcome"][metric],
                candidate=b["outcome"][metric],
                turns=[a["turns"], b["turns"]],
            )
        criteria[f"{host}_four_public_outcomes_held"] = all(
            x["candidate"] >= x["control"] for x in main.values()
        )
        a, b = (r["games"]["cavebots"]["outcome"] for r in (base, early))
        criteria[f"{host}_cave_battle_held"] = (
            a["last_scene"] == b["last_scene"] == "battle"
            and b["longest_observed_battle_s"] >= a["longest_observed_battle_s"]
        )
        hosts[host] = dict(
            tests=counts["early"],
            games=main,
            all_game_turns=[base["turns"], early["turns"]],
        )
    return dict(
        candidate=ids["candidate"],
        criteria=criteria,
        selection_supported=all(criteria.values()),
        hosts=hosts,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
