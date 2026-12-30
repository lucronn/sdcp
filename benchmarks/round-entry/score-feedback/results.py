"""Check every published grade and compare the same six players at two fixed times."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rematch import PREVIOUS
from draw import ORDER, TARGETS


def compare(scores, opponent):
    outcomes = {"wins": [], "ties": [], "losses": []}
    for name, row in scores.items():
        margin = row["r29"] - row[opponent]
        result = "wins" if margin > 0 else "losses" if margin < 0 else "ties"
        outcomes[result].append(name)
    return outcomes


def checkpoint(games, roles, seconds):
    rows, higher, sensitive = {}, {}, {}
    for name, game in games.items():
        scores = {role: game["players"][role]["scores"][seconds] for role in roles}
        for score in scores.values():
            best = score["records"][-1]
            assert score["points"] == best["points"] and score["frame"] == best["frame"]
            assert score["source"] == best["counter"] and 2 <= best["frame"] <= 20 * int(seconds) - 4
        rows[name] = {role: score["points"] for role, score in scores.items()}
        single = {role: score["unconfirmed_peak"] for role, score in scores.items()
                  if score["unconfirmed_peak"] is not None}
        if single:
            higher[name] = single
            confirmed = rows[name]
            peak = confirmed | single
            for other in roles:
                if other == "r29":
                    continue
                before = confirmed["r29"] - confirmed[other]
                after = peak["r29"] - peak[other]
                if (before > 0, before < 0) != (after > 0, after < 0):
                    sensitive.setdefault(name, []).append(other)
    positive = {role: sum(row[role] > 0 for row in rows.values()) for role in roles}
    return dict(points=rows, positive=positive, higher_single_readings=higher, changed_order_if_single=sensitive,
                vs={role: compare(rows, role) for role in roles if role != "r29"})


def targets(finish, goals):
    new = finish["vs"]
    measurements = dict(scored=finish["positive"]["r29"],
                        wins_over_r28=len(new["r28"]["wins"]),
                        losses_to_r28=len(new["r28"]["losses"]),
                        wins_over_periodic=len(new["periodic"]["wins"]))
    assert goals.keys() == measurements.keys()
    checks = {}
    for key, actual in measurements.items():
        bound = goals[key]
        if key == "losses_to_r28":
            checks[key] = dict(achieved=actual, maximum=bound, met=actual <= bound)
        else:
            checks[key] = dict(achieved=actual, minimum=bound, met=actual >= bound)
    return checks


def activity(feedback):
    attempts = feedback["schedules"]
    assert feedback["replies"] == 299
    counts = feedback["digits"]["counts"]
    graded = sum(counts.get(k, 0) for k in ("matched", "abstained", "different"))
    assert graded + counts.get("ungraded", 0) == 1196
    committed = [a for a in attempts if "committed" in a]
    assert len(committed) == feedback.get("confirmed", 0)
    conflicts = [a[field] for a in attempts for field in ("zero", "peak")
                 if a[field] and not a[field]["agrees"]]
    return dict(active=feedback["active"], presses=len(feedback["presses"]),
                interrupted=feedback.get("interrupted"), trials=len(attempts),
                peak_points=[a["peak"]["value"] if a["peak"] else None for a in attempts],
                confirmed=len(committed), digits=counts, discrepancies=conflicts)


def rematches(folder, previous):
    prior = previous / "registration.json"
    assert digest(prior) == PREVIOUS
    log = read(folder / "repeat.json")
    assert log["previous"] == PREVIOUS and log["matched"] == 1794
    assert log["release"] == read(folder / "build.json")["notebook"]
    checked = log["release"]
    if "returned" in log:
        assert log["returned"] == read(folder / "returned/hosted.json")["returned_sha256"]
        checked = log["returned"]
    plan = read(prior)
    assert set(log["games"]) == set(plan["names"])
    totals = Counter()
    games, records = {}, {}
    for name in plan["names"]:
        game = previous / "games" / name / "result.json"
        root = folder / "rematch" / name
        earlier = read(game)
        row = read(root / "result.json")
        capture = read(root / "capture.json")
        archive = root / "pictures.tar.xz"
        replay = log["games"][name]
        assert digest(game) == row["previous"] and earlier["registration"] == PREVIOUS
        assert row["capture"] == digest(root / "capture.json")
        assert row["game"] == name and digest(root / "result.json") == replay["result"]
        assert digest(archive) == capture["archive"]["sha256"]
        assert capture["player"]["notebook"] == row["player"]["notebook"] == log["release"]
        assert row["comparisons"].keys() == earlier["players"].keys()
        players = earlier["players"] | {"r29": row["player"]}
        games[name] = dict(players=players)
        card = row["player"]
        assert card["seed"] == plan["games"][name]["seed"]
        assert card["steps"] == replay["matched"] == 299 and card["receipts"] == 298
        assert card["ordered_requests"] == replay["requests"] and card["pictures"] == 1196
        assert card["relay_ms"]["maximum"] < 200
        totals.update(runs=1, replies=card["steps"], receipts=card["receipts"], pictures=card["pictures"],
                      replayed=replay["matched"], invalid_attempts=len(capture["invalid"]),
                      paired_prefixes=len(row["comparisons"]))
        records[name] = dict(result=replay["result"], relay_ms=card["relay_ms"],
                             feedback=activity(replay["feedback"]), previous=row["comparisons"]["r28"])
    roles = [*read(previous / "freeze.json")["base_order"], "r29"]
    points = {sec: checkpoint(games, roles, sec) for sec in ("30", "60")}
    worst = max(row["relay_ms"]["maximum"] for row in records.values())
    return dict(previous=PREVIOUS, replayed_notebook=checked, totals=totals,
                checkpoints=points, worst_live_ms=worst, games=records)


def verified(folder, name, case, players, totals, pin):
    root = folder / "games" / name
    game = read(root / "result.json")
    audit = read(root / "replay.json")
    assert audit["game"] == game["game"] == name and game["registration"] == pin
    assert audit["result"] == digest(root / "result.json") and game["order"] == case["order"]
    assert game["players"].keys() == audit["replays"].keys() == players.keys()
    assert game["archive"]["sha256"] == digest(root / "pictures.tar.xz")
    pairs = {f"{a}-{b}" for a, b in combinations(players, 2)}
    assert game["comparisons"].keys() == pairs
    for pair in game["comparisons"].values():
        start = pair["first_difference"]
        assert pair["matched_pictures"] == min(1196, start + 4 if start else 1196)
    totals.update(paired_prefixes=len(pairs), invalid_attempts=len(game["invalid"]),
                  archived_pictures=game["archive"]["pictures"], archive_bytes=game["archive"]["bytes"])
    for role, player in players.items():
        live = game["players"][role]
        replay = audit["replays"][role]
        assert live["seed"] == case["seed"] and live["notebook"] == player["notebook"]
        assert live["agent"] == player["modules"]["agent.py"]
        assert live["steps"] == sum(live["calls"].values()) == replay["matched"] == 299
        assert live["pictures"] == 1196 and live["receipts"] == 298
        assert live["ordered_requests"] == replay["requests"] and live["relay_ms"]["maximum"] < 200
        assert replay["latency"]["at_least_200_ms"] == 0
        totals.update(runs=1, replies=live["steps"], pictures=live["pictures"], receipts=live["receipts"],
                      replayed=replay["matched"], replays_at_least_200_ms=replay["latency"]["at_least_200_ms"])
    return game, audit


def summary(folder, pin):
    plan = folder / "registration.json"
    assert digest(plan) == pin
    draw = read(plan)
    assert draw["freeze"] == digest(folder / "freeze.json")
    lock = read(folder / "freeze.json")
    roles = lock["order"]
    assert roles == list(ORDER) and lock["targets"] == TARGETS
    assert len(set(draw["names"])) == len(draw["names"]) == len(roles) == 6
    assert roles == list(lock["players"]) and draw["names"] == list(draw["games"])
    totals = Counter()
    games, records = {}, {}
    for name, case in draw["games"].items():
        game, audit = verified(folder, name, case, lock["players"], totals, pin)
        games[name] = game
        players = game["players"]
        final = {k: p["scores"]["60"] for k, p in players.items()}
        records[name] = dict(result=audit["result"], replay=digest(folder / "games" / name / "replay.json"),
                             invalid_attempts=len(game["invalid"]),
                             presses={k: p["calls"].get("press_key", 0) for k, p in players.items()},
                             replay_max_ms={k: r["latency"]["maximum_ms"] for k, r in audit["replays"].items()},
                             feedback=activity(audit["replays"]["r29"]["feedback"]),
                             unread_current={k: s["unread"] for k, s in final.items()},
                             relay_ms={k: p["relay_ms"] for k, p in players.items()})
    limits = {role: max(row["relay_ms"][role]["maximum"] for row in records.values()) for role in roles}
    points = {sec: checkpoint(games, roles, sec) for sec in ("30", "60")}
    return dict(registration=pin, totals=totals, worst_live_ms=limits,
                checkpoints=points, targets_at_60=targets(points["60"], lock["targets"]), games=records)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("benchmarks", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--registration", help="Use this registration digest for the new games")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    args = parser.parse_args()
    previous = args.benchmarks / "round-entry/one-key"
    sys.path.insert(0, str(previous.resolve()))
    from panel import digest, read

    if args.registration:
        result = summary(args.folder, args.registration)
    else:
        result = rematches(args.folder, previous)
    print(json.dumps(result, indent=2, allow_nan=False))
