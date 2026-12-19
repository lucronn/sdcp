"""Remeasure the six ten-minute games and the registered survival and pickup thresholds."""

import json
from observed_openings import HERE
from audit import long_game

LONG = HERE.parent / "long-games"


def archive(role, name):
    if role == "control" and name != "holdout":
        return LONG / f"trial-{name}.tar.xz"
    return HERE / f"{role}-{name}.tar.xz"


def measure():
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    identities = {
        role: json.loads((directory / "identity.json").read_bytes())
        for role, directory in (("control", LONG), ("trial", HERE))
    }
    assert (
        identities["control"]["candidate"]
        == identities["trial"]["parent"]
        == protocol["active"]
    )
    fields = (
        "notebook",
        "seed",
        "seconds",
        "opening",
        "turns",
        "scheduled",
        "missing_decisions",
        "gateway_round_trip_ms",
        "replaced",
        "pickups",
        "maximum_body",
        "last_visible_length",
        "pictured_resets",
        "longest_pickup_gap_s",
        "longest_pickup_gap_bounds_s",
        "by_minute",
    )
    games, criteria, seeds = {}, {}, set()
    for name, settings in protocol["settings"].items():
        pair = {}
        for role, identity in identities.items():
            full = long_game(
                archive(role, name), settings, identity, protocol["seconds"]
            )
            pair[role] = {k: full[k] for k in fields}
            pair[role]["restart_seconds"] = [e["seconds"] for e in full["collapses"]]
        before, after = pair["control"], pair["trial"]
        assert before["opening"] == after["opening"] and before["seed"] == after["seed"]
        assert before["seed"] not in seeds
        seeds.add(before["seed"])
        criteria[name + "_food"] = (
            after["pickups"]
            >= before["pickups"] * protocol["criteria"]["minimum_food_fraction"]
        )
        criteria[name + "_longest"] = after["maximum_body"] >= before["maximum_body"]
        criteria[name + "_resets"] = (
            after["pictured_resets"] <= before["pictured_resets"]
        )
        games[name] = pair
    assert set(games) == {"wide", "fresh", "holdout"}
    criteria["fewer_resets_on_one"] = any(
        pair["trial"]["pictured_resets"] < pair["control"]["pictured_resets"]
        for pair in games.values()
    )
    return dict(
        games=games,
        criteria=criteria,
        eligible_for_ordinary_qualification=all(criteria.values()),
    )


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
