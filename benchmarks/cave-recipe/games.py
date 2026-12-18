"""Reconcile every Q against its pictured price, balances and organizer receipts."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

import polars as pl
from PIL import Image

from check import POINT, CAVE_SITE, cave_tooltip

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "cave-building-spend"
sys.path.insert(0, str(PRIOR))
from fields import read_number
from public_observer import applied, cave_ink


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def picture(h, kind, manifest):
    path = HERE / "proof" / (h + "-" + kind + ".png")
    assert sha256(path.read_bytes()).hexdigest() == manifest[h][kind]
    with Image.open(path) as im:
        return im.copy()


def paid(start, first, price, turns, manifest):
    grid = first["grid_frames"]
    initial = picture(first["image_sha256"], "hud", manifest)
    balance = [
        read_number(cave_ink(initial), x, practice=True) for x in (123, 416, 749)
    ]
    needed = [price.get(k, 0) for k in ("energy", "iron", "stone")]
    if None in balance or any(a < b for a, b in zip(balance, needed, strict=True)):
        return None
    previous = first
    for frame in range(start + grid, start + 33, grid):
        turn = turns.get(frame)
        if (
            turn is None
            or turn["cave_scene"] != "battle"
            or turn["grid_frames"] != grid
        ):
            break
        tool = previous["tool"]
        if tool != ("press_key" if previous is first else "skip"):
            break
        if not applied(turn["previous"], tool, previous["frame"], frame):
            break
        h = turn["image_sha256"]
        if h not in manifest or "hud" not in manifest[h]:
            break
        after = read_number(cave_ink(picture(h, "hud", manifest)), 749, practice=True)
        if after == balance[2] - price["stone"]:
            return {
                "frame": start,
                "confirmed": frame,
                "balances": balance,
                "stone_after": after,
                "offer_picture": first["image_sha256"],
                "payment_picture": h,
            }
        previous = turn
    return None


def dig_frames(turns, images):
    digs = []
    for t in turns.values():
        dig = t.get("dig_outcome", {})
        if dig.get("outcome") != "excavated":
            continue
        first, a, b = dig["pictures"]
        assert (
            first["frame"] == dig["click_frame"] < a["frame"] < b["frame"] <= t["frame"]
        )
        assert first["stone"] < a["stone"] and first["stone"] < b["stone"]
        assert turns[first["frame"]]["tool"] == "click" and dig["image"] in images
        for seen in (first, a, b):
            assert seen["sha256"] == turns[seen["frame"]]["image_sha256"]
        digs.append(t["frame"])
    return digs


def journal(folder, name, expected):
    g = read(folder / (name + ".json.gz"))
    practice = g["practice"]
    [official] = g["official"]
    assert practice["notebook_sha256"] == g["ready"] == expected
    assert (
        practice["source_sha256"] == g["source"]
        and official["status"] == "ok"
        and official["seed"] == practice["seed"]
    )
    assert pl.read_parquet(folder / (name + ".parquet")).to_dicts() == [
        practice["gateway_row"]
    ]
    turns = {t["frame"]: t for t in g["turns"]}
    assert len(turns) == official["steps"] == practice["steps"] == len(g["turns"])
    for t, step, clock in zip(g["turns"], g["policy"], g["timings"], strict=True):
        assert t["frame"] == clock["frame"] == step["frame"] and clock["ok"]
        assert t["previous"] == step["receipt"]
        assert (t["tool"], t["params"]) == (
            step["action"]["tool"],
            step["action"]["params"],
        )
        if step["picture"]:
            assert step["picture"] == t["image_sha256"]
    return g, turns


def summary(game, turns, payments):
    practice = game["practice"]
    digs = dig_frames(turns, game["images"])
    assert len(digs) == practice["cave_digs"]["excavated"]
    interval = practice["cave_survival"]["best_battle_hud_interval"]
    first, last = interval["start_frame"], interval["end_frame"]
    assert all(
        turns[f]["cave_scene"] == "battle"
        for f in range(first, last + 1, turns[first]["grid_frames"])
    )
    assert turns[last]["seconds"] - turns[first]["seconds"] == interval["duration_s"]
    return {
        "notebook": game["ready"],
        "turns": len(turns),
        "missed": practice["decision_grid"]["unobserved_points"],
        "errors": sum(practice[k] for k in ("agent_errors", "refused", "dropped")),
        "pictured_battle_seconds": interval["duration_s"],
        "organizer_score": practice["raw_score"],
        "by_seconds": {
            str(s): {
                "excavations": sum(f < s * 20 for f in digs),
                "paid_buildings": sum(p["confirmed"] < s * 20 for p in payments),
            }
            for s in (60, 90)
        },
        "paid": payments,
    }


def comparison():
    manifest = read(HERE / "proof.json")
    labels = read(HERE / "offers.json")
    identities = read(HERE / "identity.json")
    results, records = {}, {}
    observed_offers = set()
    role_paths = {
        "selected": (
            PRIOR / "games",
            "mac-followup-parent",
            read(PRIOR / "identity.json")["parent"],
        )
    }
    for role in ("control", "candidate"):
        role_paths[role] = (HERE / "games", "mac-" + role, identities[role])
    role_paths["direct"] = (
        HERE / "games",
        "mac-direct",
        read(HERE / "direct.json")["candidate"],
    )
    for role, (folder, name, expected) in role_paths.items():
        g, turns = journal(folder, name, expected)
        records[role] = g["turns"]
        paid_rows = []
        if role == "selected":
            from verify import summarize

            baseline = summarize(name)
            assert baseline["errors"] == 0
            for t in turns.values():
                if event := t.get("cave_build_spend"):
                    paid_rows.append(
                        {"frame": event["frame"], "confirmed": event["observed_frame"]}
                    )
        else:
            for step, t in zip(g["policy"], g["turns"], strict=True):
                if (t["tool"], t["params"]) != ("press_key", {"key": "q"}):
                    continue
                before = step["before"]
                assert (
                    before["action"] == "inspect site" and before["frame"] < t["frame"]
                )
                pt = before["hover"] or before["point"]
                assert step["held"]["pointer"] == [
                    round(pt[0] * 1600 / 960),
                    round(pt[1] * 900 / 540),
                ]
                h = t["image_sha256"]
                observed_offers.add(h)
                label = labels[h]
                assert cave_tooltip(
                    picture(h, "offer", manifest), POINT, (8, 34), CAVE_SITE
                )
                assert label["key"] == "Q" and label["name"] in ("Generator", "Smelter")
                price = (
                    {"iron": 1, "stone": 6}
                    if label["name"] == "Generator"
                    else {"energy": 3, "iron": 2, "stone": 5}
                )
                assert label["price"] == price
                event = paid(t["frame"], t, price, turns, manifest)
                if event:
                    event["point"] = pt
                    paid_rows.append(event)
                    first_followup = t["frame"] + t["grid_frames"]
                    observed = turns[first_followup]
                    for changes in ({"ok": False}, {"dropped": True}, {"tool": "move"}):
                        broken = dict(
                            observed, previous={**observed["previous"], **changes}
                        )
                        assert (
                            paid(
                                t["frame"],
                                t,
                                price,
                                {**turns, first_followup: broken},
                                manifest,
                            )
                            is None
                        )
            ordinary = [
                (t["cave_build_spend"]["frame"], t["frame"])
                for t in turns.values()
                if "cave_build_spend" in t
            ]
            assert all(
                pair in [(p["frame"], p["confirmed"]) for p in paid_rows]
                for pair in ordinary
            )
        results[role] = summary(g, turns, paid_rows)
    assert set(labels) == observed_offers
    prior = read(PRIOR / "games/mac-followup-scoped.json.gz")["turns"]

    def packet(t):
        return (t["frame"], t["image_sha256"], t["tool"], t["params"])

    assert list(map(packet, prior)) == list(map(packet, records["control"]))
    for parent, trial in (("control", "candidate"), ("selected", "direct")):
        for before, after in zip(records[parent], records[trial]):
            if packet(before) != packet(after):
                results[trial]["first_difference"] = {
                    "frame": before["frame"],
                    "trial_frame": after["frame"],
                    "same_picture": before["image_sha256"] == after["image_sha256"],
                    "parent": [before["tool"], before["params"]],
                    "trial": [after["tool"], after["params"]],
                }
                break
    return results


if __name__ == "__main__":
    print(json.dumps(comparison(), indent=2))
