"""Join saved-notebook decisions, purchased sites, paid balances and independently pictured digs."""

import gzip
import json
from hashlib import sha256
from pathlib import Path

import polars as pl
from fields import grade

HERE = Path(__file__).resolve().parent
GAMES = HERE / "games"


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def applied(receipt, tool, previous, frame):
    return (
        receipt["ok"]
        and receipt["tool"] == tool
        and receipt["frame"] == frame
        and receipt["error"] is None
        and not any(receipt.get(k) for k in ("notice", "replaced", "dropped"))
        and previous < receipt["run_frame"] <= receipt["received_frame"] <= frame
    )


def summarize(name, *, games=GAMES, identity=None, role=None):
    record = read(games / (name + ".json.gz"))
    if identity is None:
        family = HERE / "scoped" if "scoped" in name else HERE
        identity = family / "identity.json"
    ids = read(identity)
    if role is None:
        role = "parent" if "parent" in name else "candidate"
    practice = record["practice"]
    [official] = record["official"]
    assert practice["notebook_sha256"] == record["ready"] == ids[role]
    assert practice["source_sha256"] == record["source"] == ids[role + "_agent"]
    assert record["observer"] == ids["practice_reader"]
    assert official["status"] == "ok" and official["seed"] == practice["seed"]
    assert official["steps"] == practice["steps"] == len(record["turns"])
    assert pl.read_parquet(games / (name + ".parquet")).to_dicts() == [
        practice["gateway_row"]
    ]
    turns, policy, costs = {}, {}, {}
    offers, payments, recognized, digs, revisits = {}, {}, {}, [], []
    paid = {}
    for turn, step, timing in zip(
        record["turns"], record["policy"], record["timings"], strict=True
    ):
        frame = turn["frame"]
        assert (
            frame == step["frame"] == timing["frame"]
            and frame not in turns
            and timing["ok"]
        )
        assert (
            turn["seconds"] == step["seconds"] and step["receipt"] == turn["previous"]
        )
        assert (turn["tool"], turn["params"]) == (
            step["action"]["tool"],
            step["action"]["params"],
        )
        if step["picture"]:
            assert step["picture"] == turn["image_sha256"]
            assert (
                record["images"]["policy/pictures/" + step["picture"] + ".jpg"]
                == step["picture"] + ".jpg"
            )
        turns[frame], policy[frame] = turn, step
        if turn["cave_scene"] != "battle":
            paid.clear()
        if "cave_build_offer" in turn:
            offer = turn["cave_build_offer"]
            assert (
                offer["frame"] == frame
                and step["action"]["params"] == {"key": "q"}
                and step["action"]["tool"] == "press_key"
            )
            before, after = step["before"], step["after"]
            assert (
                before["action"] == "inspect site"
                and after["action"] == "build"
                and before["point"] == after["point"]
            )
            assert (
                offer["point"] == (before["hover"] or before["point"])
                and offer["recipe"] == after["tile"]
            )
            assert offer["cost"] == {"smelter": 5, "power": 6}[offer["recipe"]]
            assert record["images"][offer["image"]] == turn["image_sha256"] + ".jpg"
            offers[frame] = offer
        if "cave_build_spend" in turn:
            spend = turn["cave_build_spend"]
            start = spend["frame"]
            offer = offers[start]
            assert (
                spend["observed_frame"] == frame
                and spend["stone_after"] == offer["stone"] - offer["cost"]
            )
            assert record["images"][spend["image"]] == turn["image_sha256"] + ".jpg"
            grid = turn["grid_frames"]
            assert spend["applied_frame"] == start + grid and frame > start
            for point in range(start + grid, frame + 1, grid):
                assert applied(
                    turns[point]["previous"],
                    "press_key" if point == start + grid else "skip",
                    point - grid,
                    point,
                )
            payments[start] = spend
            site = tuple(policy[start]["after"]["point"])
            paid[site] = start
        if step["added"]:
            before = step["before"]
            assert (
                len(step["added"]) == 1
                and before["action"] == "build"
                and step["added"] == [before["point"]]
            )
            start = round(before["time"] * turn["fps"])
            assert (
                policy[start]["action"]["tool"] == "press_key"
                and policy[start]["after"]["point"] == before["point"]
            )
            assert start not in recognized
            recognized[start] = frame
        if (
            step["after"]
            and turn["tool"] == "move"
            and step["after"]["action"] == "inspect site"
        ):
            site = tuple(step["after"]["point"])
            if site in paid:
                assert (
                    step["visited_after_offer"]
                    and tuple(step["after"]["point"]) == site
                )
                revisits.append([paid[site], frame])
        if (result := turn.get("dig_outcome", {})).get("outcome") == "excavated":
            first, a, b = result["pictures"]
            assert (
                first["frame"]
                == result["click_frame"]
                < a["frame"]
                < b["frame"]
                <= frame
            )
            assert a["stone"] > first["stone"] and b["stone"] > first["stone"]
            for photo in (first, a, b):
                assert photo["sha256"] == turns[photo["frame"]]["image_sha256"]
            assert turns[first["frame"]]["tool"] == "click" and record["images"][
                result["image"]
            ].endswith(".png")
            digs.append(first["frame"])
    assert list(payments.values()) == practice["cave_builds"]["verified"]
    assert len(digs) == len(set(digs)) == practice["cave_digs"]["excavated"]
    assert [
        offer for frame, offer in offers.items() if frame not in payments
    ] == practice["cave_builds"]["unconfirmed"]
    assert practice["cave_builds"]["q_presses"] == sum(
        t["tool"] == "press_key" and t["key"] == "q" for t in turns.values()
    )
    for start, spend in payments.items():
        turn = policy[start]
        costs[start] = {
            "site": turn["after"]["point"],
            "recipe": spend["recipe"],
            "stone_before": spend["stone"],
            "stone_after": spend["stone_after"],
            "participant_before": turn["after"]["stone"],
            "independently_seen": spend["observed_frame"],
            "participant_seen": recognized.get(start),
            "picture": turn["picture"],
            "later_visits": [end for issued, end in revisits if start == issued],
        }
    grid = practice["decision_grid"]
    return {
        "seed": practice["seed"],
        "date": practice["practice_date"],
        "steps": len(turns),
        "missed": grid["unobserved_points"],
        "errors": sum(practice[k] for k in ("agent_errors", "refused", "dropped")),
        "battle_seconds": practice["cave_survival"]["open_battle_hud_interval_s"],
        "digs": len(digs),
        "buildings": len(payments),
        "purchased_site_revisits": len(revisits),
        "payments": costs,
        "unverified_confirmations": sorted(recognized.keys() - payments.keys()),
        "organizer_score": official["score"],
        "normalized": practice["gateway_row"]["score"],
    }


def compare(a, b):
    assert a["seed"] == b["seed"] and a["date"] == b["date"]

    def paid_sites(run):
        return {
            (tuple(event["site"]), event["recipe"]): event["independently_seen"]
            for event in run["payments"].values()
        }

    start, end = paid_sites(a), paid_sites(b)
    return {
        "clean": not any(v["missed"] or v["errors"] for v in (a, b)),
        "digs": b["digs"] - a["digs"],
        "buildings": b["buildings"] - a["buildings"],
        "battle_seconds": round(b["battle_seconds"] - a["battle_seconds"], 1),
        "fewer_paid_site_visits": a["purchased_site_revisits"]
        - b["purchased_site_revisits"],
        "unverified_confirmations": len(b["unverified_confirmations"]),
        "common_paid_sites": [
            {
                "site": point,
                "recipe": recipe,
                "parent_spend_frame": start[point, recipe],
                "trial_spend_frame": end[point, recipe],
            }
            for point, recipe in sorted(start.keys() & end.keys())
        ],
    }


def first_changed_move(left, right):
    records = [read(GAMES / (name + ".json.gz")) for name in (left, right)]
    rows = [
        {r["frame"]: (r, s) for r, s in zip(g["turns"], g["policy"], strict=True)}
        for g in records
    ]
    common = sorted(rows[0].keys() & rows[1].keys())
    for frame in common:
        (a, x), (b, y) = (side[frame] for side in rows)
        if x["action"] != y["action"]:
            return {
                "frame": frame,
                "same_picture": a["image_sha256"] == b["image_sha256"],
                "left_picture": a["image_sha256"],
                "right_picture": b["image_sha256"],
                "left_action": x["action"],
                "right_action": y["action"],
                "left_balances": x["balances"],
                "right_balances": y["balances"],
            }
    return None


def continuation(role):
    short = read(GAMES / ("mac-" + role + ".json.gz"))["turns"]
    longer = read(GAMES / ("mac-followup-" + role + ".json.gz"))["turns"]
    early = {t["frame"]: t for t in longer if t["frame"] <= short[-1]["frame"]}
    common = [t for t in short if t["frame"] in early]
    matches = lambda t, keys: all(early[t["frame"]][key] == t[key] for key in keys)
    return {
        "short_turns": len(short),
        "long_turns_through_last_short_frame": len(early),
        "common_turns": len(common),
        "same_picture": sum(matches(t, ("image_sha256",)) for t in common),
        "same_action": sum(matches(t, ("tool", "params")) for t in common),
    }


def verify():
    ids = read(HERE / "identity.json")
    assert sha256((HERE / "eight.patch").read_bytes()).hexdigest() == ids["patch"]
    scoped_ids = read(HERE / "scoped/identity.json")
    assert (
        scoped_ids["parent"] == ids["parent"]
        and sha256((HERE / "scoped/eight.patch").read_bytes()).hexdigest()
        == scoped_ids["patch"]
    )
    fields = grade()
    assert fields == read(HERE / "runtime-fields.json")
    cache = read(HERE / "scope-check.json")
    suites = read(HERE / "scoped/suites.json")
    assert (
        cache["fields"] == len(fields)
        and cache["source"] == scoped_ids["candidate_agent"]
        and cache["reset"]
    )
    assert [v[-1] for v in cache["cache_sequence"]] == [10, 10, 18, 18, 10, 18, 10]
    assert set(suites) == {"mac", "linux"} and all(
        r["source"] == cache["source"]
        and r["tests"] > 0
        and r["errors"] == r["failures"] == r["skipped"] == 0
        for r in suites.values()
    )
    groups = {}
    for field in fields:
        group = groups.setdefault(
            field["group"], {"fields": 0, "parent": 0, "candidate": 0}
        )
        group["fields"] += 1
        for role in ("parent", "candidate"):
            group[role] += field[role] == field["printed"]
    all_runs = {
        file.name.removesuffix(".json.gz"): summarize(
            file.name.removesuffix(".json.gz")
        )
        for file in sorted(GAMES.glob("*.json.gz"))
    }
    prior = all_runs["mac-parent"]["payments"][608]
    assert (
        prior["participant_before"] == 10
        and prior["stone_before"] == 18
        and prior["stone_after"] == 12
    )
    assert prior["participant_seen"] is None and prior["later_visits"]
    trials = {}
    for role in ("candidate", "scoped"):
        pairs = {}
        for prefix in ("mac", "linux", "mac-september"):
            names = [prefix + "-" + r for r in ("parent", role)]
            pair = compare(*(all_runs[name] for name in names))
            repeat = [prefix + "-repeat-" + r for r in ("parent", role)]
            if not pair["clean"] and all(name in all_runs for name in repeat):
                pair = compare(*(all_runs[name] for name in repeat))
                names = repeat
            pairs[prefix] = {
                **pair,
                "attempts": names,
                "first_changed_move": first_changed_move(*names),
            }
        site = [
            x
            for x in all_runs["mac-" + role]["payments"].values()
            if x["site"] == prior["site"]
        ]
        recognized = any(x["participant_seen"] and not x["later_visits"] for x in site)
        exact = any(
            x["participant_seen"]
            and not x["later_visits"]
            and x["picture"] == prior["picture"]
            and x["participant_before"] == 18
            and x["stone_after"] == 12
            for x in site
        )
        passed = (
            recognized
            and (role != "scoped" or exact)
            and all(
                t["clean"]
                and t["digs"] >= 0
                and t["buildings"] >= 0
                and t["battle_seconds"] >= -1
                and not t["unverified_confirmations"]
                for t in pairs.values()
            )
            and any(t["digs"] > 0 or t["buildings"] > 0 for t in pairs.values())
        )
        trials[role] = {
            "original_site_confirmed_without_revisit": recognized,
            "same_original_transaction": exact,
            "minute_gate": bool(passed),
            "pairs": pairs,
        }
    extended = {role: continuation(role) for role in ("parent", "scoped")}
    return {
        "optics": groups,
        "trials": trials,
        "followup_prefix": extended,
        "games": all_runs,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
