"""Measure both four-minute pairs and apply the previously registered screening criteria."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "long-games"
sys.path.insert(0, str(PREVIOUS))
from audit import long_game
from compare import study


def measure():
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    ids = {
        name: json.loads((path / "identity.json").read_bytes())
        for name, path in (("control", PREVIOUS), ("trial", HERE))
    }
    assert ids["trial"]["parent"] == ids["control"]["candidate"] == protocol["parent"]
    out = {}
    for layout, setting in protocol["settings"].items():
        pair = {
            role: long_game(
                HERE / f"{role}-{layout}.tar.xz",
                setting,
                book,
                protocol["minutes"] * 60,
            )
            for role, book in ids.items()
        }
        assert (
            pair["control"]["seed"] == pair["trial"]["seed"]
            and pair["control"]["opening"] == pair["trial"]["opening"]
        )
        out[layout] = pair
    assert out["wide"]["control"]["seed"] != out["fresh"]["control"]["seed"]
    return out


def screen(games=None):
    if games is None:
        games = json.loads((HERE / "games.json").read_bytes())
    registered = json.loads((HERE / "protocol.json").read_bytes())["criteria"]
    better = False
    conditions = {}
    for layout, pair in games.items():
        a, b = pair["control"], pair["trial"]
        delta = b["pictured_resets"] - a["pictured_resets"]
        conditions[layout + "_resets_held"] = (
            delta <= registered["maximum_additional_resets_each"]
        )
        conditions[layout + "_maximum_held"] = (
            b["maximum_body"]
            >= a["maximum_body"] * registered["minimum_maximum_ratio_each"]
        )
        conditions[layout + "_food_held"] = (
            b["pickups"] >= a["pickups"] * registered["minimum_food_ratio_each"]
        )
        better = better or delta < 0
    conditions["at_least_one_fewer_reset"] = better
    return dict(criteria=conditions, qualified_for_long_games=all(conditions.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", choices=("games", "changes", "screen"))
    mode = p.parse_args().report
    data = (
        measure()
        if mode == "games"
        else screen()
        if mode == "screen"
        else {k: study(k, HERE) for k in ("wide", "fresh")}
    )
    print(json.dumps(data, indent=2))
