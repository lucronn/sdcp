"""Summarize the six registered pairings after restoring and replaying the cameras with verify.py."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from panel import digest, read

REGISTRATION = "34863c75ed54634abdeba76fa3ace1928330e31501071b84342e76dd65be2902"


def compare(scores, opponent):
    outcomes = {"wins": [], "ties": [], "losses": []}
    for name, row in scores.items():
        margin = row["r28"] - row[opponent]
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
                if other == "r28":
                    continue
                before = confirmed["r28"] - confirmed[other]
                after = peak["r28"] - peak[other]
                if (before > 0, before < 0) != (after > 0, after < 0):
                    sensitive.setdefault(name, []).append(other)
    positive = {role: sum(row[role] > 0 for row in rows.values()) for role in roles}
    return dict(points=rows, positive=positive, higher_single_readings=higher, changed_order_if_single=sensitive,
                vs={role: compare(rows, role) for role in roles if role != "r28"})


def targets(finish, goals):
    new = finish["vs"]
    measurements = dict(scored=finish["positive"]["r28"],
                        wins_over_r27=len(new["r27"]["wins"]),
                        losses_to_r27=len(new["r27"]["losses"]),
                        wins_over_periodic=len(new["periodic"]["wins"]))
    assert goals.keys() == measurements.keys()
    checks = {}
    for key, actual in measurements.items():
        bound = goals[key]
        if key == "losses_to_r27":
            checks[key] = dict(achieved=actual, maximum=bound, met=actual <= bound)
        else:
            checks[key] = dict(achieved=actual, minimum=bound, met=actual >= bound)
    return checks


def activity(feedback):
    if not feedback["recognized"]:
        return dict(recognized=False)
    trials = []
    for event in feedback["rhythms"]:
        prior = event["previous"]
        if prior is not None:
            trials.append(dict(period_ms=prior["period_ms"], down_ms=prior["down_ms"],
                               active_ms=prior["active_frames"] * 50))
    assert len(trials) == feedback["confirmed"]
    return dict(recognized=True, interrupted=feedback["interrupted"],
                attempts_with_feedback=len(trials), completed_trials=trials,
                holds_ms=dict(sorted(Counter(tap["hold_ms"] for tap in feedback["presses"]).items())))


def verified(folder, name, case, players, totals):
    root = folder / "games" / name
    game = read(root / "result.json")
    audit = read(root / "replay.json")
    assert audit["game"] == game["game"] == name and game["registration"] == REGISTRATION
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
        totals.update(runs=1, replies=live["steps"], pictures=live["pictures"], receipts=live["receipts"],
                      replayed=replay["matched"], replays_at_least_200_ms=replay["latency"]["at_least_200_ms"])
    return game, audit


def summary(folder):
    plan = folder / "registration.json"
    assert digest(plan) == REGISTRATION
    draw = read(plan)
    assert draw["freeze"] == digest(folder / "freeze.json")
    lock = read(folder / "freeze.json")
    roles = lock["base_order"]
    assert len(set(draw["names"])) == len(draw["names"]) == len(roles) == 6
    assert roles == list(lock["players"]) and draw["names"] == list(draw["games"])
    totals = Counter()
    games, records = {}, {}
    for name, case in draw["games"].items():
        game, audit = verified(folder, name, case, lock["players"], totals)
        games[name] = game
        players = game["players"]
        final = {k: p["scores"]["60"] for k, p in players.items()}
        records[name] = dict(result=audit["result"], replay=digest(folder / "games" / name / "replay.json"),
                             invalid_attempts=len(game["invalid"]),
                             presses={k: p["calls"].get("press_key", 0) for k, p in players.items()},
                             feedback=activity(audit["replays"]["r28"]["feedback"]),
                             unread_current={k: s["unread"] for k, s in final.items()},
                             relay_ms={k: p["relay_ms"] for k, p in players.items()})
    limits = {role: max(row["relay_ms"][role]["maximum"] for row in records.values()) for role in roles}
    points = {sec: checkpoint(games, roles, sec) for sec in ("30", "60")}
    return dict(registration=REGISTRATION, totals=totals, worst_live_ms=limits,
                checkpoints=points, targets_at_60=targets(points["60"], lock["targets"]), games=records)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    print(json.dumps(summary(parser.parse_args().folder), indent=2, allow_nan=False))
