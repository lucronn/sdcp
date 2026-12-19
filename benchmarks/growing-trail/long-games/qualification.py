"""Apply the previously registered long-game and ordinary-practice selection measures."""

import json
from pathlib import Path
from ordinary_outcomes import ordinary_measures

HERE = Path(__file__).resolve().parent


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
    assert set(games) == {"wide", "fresh"}
    ordinary_criteria, hosts = ordinary_measures(HERE, ids, ordinary)
    criteria.update(ordinary_criteria)
    return dict(
        candidate=ids["candidate"],
        parent=ids["parent"],
        criteria=criteria,
        selection_supported=all(criteria.values()),
        hosts=hosts,
    )


if __name__ == "__main__":
    print(json.dumps(select(), indent=2))
