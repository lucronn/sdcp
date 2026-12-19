"""Apply the previously registered long-game and ordinary-practice selection measures."""

import json
from pathlib import Path
import re
from circuits import circuit

HERE = Path(__file__).resolve().parent
MEASURES = {
    "off_line": "points",
    "blarglike": "points",
    "asteroid_capitalist": "dollars",
    "cavebots": "paid_buildings",
}


def weak(game, new, old):
    key = MEASURES[game]
    if new[key] < old[key]:
        return True
    if game == "cavebots":
        return (old["last_scene"] == "battle" and new["last_scene"] != "battle") or new[
            "longest_observed_battle_s"
        ] < old["longest_observed_battle_s"]
    return False


def select():
    read = lambda name: json.loads((HERE / name).read_bytes())
    ids, protocol, games, ordinary = map(
        read, ("identity.json", "protocol.json", "paired.json", "ordinary.json")
    )
    choices = protocol["criteria"]
    criteria = {}
    gains = []
    for label, pair in games.items():
        old, new = pair["control"], pair["trial"]
        assert new["notebook"] == ids["candidate"] and old["notebook"] == ids["parent"]
        assert (
            new["seed"] == old["seed"]
            and new["opening"] == old["opening"]
            and new["seconds"] == old["seconds"] == protocol["minutes"] * 60
        )
        gains.append(new["maximum_body"] - old["maximum_body"])
        criteria[label + "_maximum_held"] = (
            new["maximum_body"]
            >= old["maximum_body"] * choices["minimum_maximum_ratio_each"]
        )
        criteria[label + "_no_extra_collapses"] = (
            new["pictured_resets"] - old["pictured_resets"]
            <= choices["maximum_additional_collapses_each"]
        )
        criteria[label + "_kept_pickups"] = (
            new["pickups"] >= old["pickups"] * choices["minimum_pickup_ratio_each"]
        )
    criteria["longer_on_at_least_one_setting"] = (
        max(gains) >= choices["minimum_extra_maximum_on_one_board"]
    )
    hosts = {}
    for name, records in ordinary.items():
        old, new = records["control"], records["trial"]
        tests = (HERE / (name + "-suite.txt")).read_text()
        m = re.search(r"^Ran (\d+) tests in [\d.]+s\s+OK\s*\Z", tests, re.M)
        assert m and int(m[1]) >= 350
        outcomes = {}
        for game in MEASURES:
            a, b = (r["games"][game] for r in (old, new))
            assert not any(b[k] for k in ("refused", "dropped", "errors"))
            passed = not weak(game, b["outcome"], a["outcome"])
            outcomes[game] = dict(
                control=a["outcome"],
                trial=b["outcome"],
                turns=[a["turns"], b["turns"]],
                first_held=passed,
            )
            if name == "linux" and not passed:
                replay = {}
                for role, book in (
                    ("trial", ids["candidate"]),
                    ("control", ids["parent"]),
                ):
                    sample, _ = circuit(
                        HERE / "repeats" / f"{role}-{game}.tar.xz", book, {game}, 30
                    )
                    expected_module = ids[
                        "module" if role == "trial" else "parent_module"
                    ]
                    assert sample["served"]["agent"] == ids["agent"]
                    assert sample["served"]["growing_trail"] == expected_module
                    g = sample["games"][game]
                    assert g["seed"] == a["seed"] and not any(
                        g[k] for k in ("refused", "dropped", "errors")
                    )
                    replay[role] = g
                passed = not weak(
                    game, replay["trial"]["outcome"], replay["control"]["outcome"]
                )
                outcomes[game]["registered_repeat"] = replay
            criteria[name + "_" + game] = passed
        hosts[name] = dict(
            tests=int(m[1]), all_game_turns=[old["turns"], new["turns"]], games=outcomes
        )
    assert set(hosts) == {"linux", "mac"} and set(games) == {"wide", "fresh"}
    plan = read("linux-repeat-plan.json")
    linux = hosts["linux"]["games"]
    assert set(plan["repeats"]) == {
        game for game, values in linux.items() if not values["first_held"]
    }
    for game, values in linux.items():
        for role in ("control", "trial"):
            first = values[role]
            measured = [first[MEASURES[game]]]
            if game == "cavebots":
                measured.extend(
                    [
                        first["longest_observed_battle_s"],
                        int(first["last_scene"] == "battle"),
                    ]
                )
            assert plan[role][game] == measured
    return dict(
        candidate=ids["candidate"],
        parent=ids["parent"],
        criteria=criteria,
        selection_supported=all(criteria.values()),
        hosts=hosts,
    )


if __name__ == "__main__":
    print(json.dumps(select(), indent=2))
