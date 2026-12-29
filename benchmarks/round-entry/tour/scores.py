"""Verify a complete score table and measure which additional runs needed storage."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from tour import BUILDS, DOWNLOADS, GAMES, REGISTRATION, digest, read


PLAYERS = ("ranked", *BUILDS)


def check_attempts(row, role):
    checks = row["attempts"][role]
    assert checks and len({c["camera"] for c in checks}) == len(checks)
    for attempt in checks[:-1]:
        change = attempt["change"]
        assert change and change["actual"] != change["expected"]
        assert attempt["turns"] * 4 == change["frame"] and 1 <= attempt["turns"] <= 149
    final = checks[-1]
    assert final["turns"] == 149 and final["change"] is None
    result = row["players"][role]
    assert final["camera"] == result["camera"] and final["requests"] == result["ordered_requests"]


def check_game(folder, group, game, original):
    row = read(folder / "result.json")
    assert (row["registration"], row["group"], row["game"]) == (REGISTRATION, group, game)
    assert tuple(row["players"]) == PLAYERS and tuple(row["attempts"]) == tuple(BUILDS)
    assert row["players"]["ranked"]["camera"] == "ranked"
    assert set(row["added"]) == {r for r in BUILDS if row["players"][r]["camera"] == r}
    assert {p.name for p in folder.iterdir()} == {"result.json", *(r + ".tar.xz" for r in row["added"])}
    for role in BUILDS:
        check_attempts(row, role)
    for role, result in row["players"].items():
        assert 0 <= result["score"] <= 8 and sum(result["calls"].values()) == 149
        assert result["active"] == 149 - result["calls"].get("skip", 0)
        assert bool(result["first_point_frame"]) == bool(result["score"])
        if result["score"]:
            assert result["entry_frame"] < result["first_point_frame"] <= 596
        name = result["camera"]
        if name in row["added"]:
            if role != name:
                assert role == "r24" and name == "r19" and result == row["players"]["r19"]
                continue
            data = row["added"][name]
            archive = folder / (name + ".tar.xz")
            assert digest(archive) == data["sha256"] and archive.stat().st_size == data["archive_bytes"]
            assert data["relay_ms"]["maximum"] < 200 and data["metadata_files"] == 6
            assert len(data["events"]) == result["score"]
        else:
            prior = original["players"][name]
            for field, value in result.items():
                if field != "camera":
                    assert prior[field] == value, (group, game, name, field)
    for left, right in combinations(PLAYERS, 2):
        pair = row["comparisons"][left + "-" + right]
        assert pair["common_pictures"] == (pair["first_change"] or 596)
        if pair["first_change"] is None:
            assert row["players"][left]["score"] == row["players"][right]["score"]
    return row


def coverage(rows):
    totals = {}
    for role in PLAYERS:
        cards = [row["players"][role] for row in rows]
        totals[role] = dict(points=sum(c["score"] for c in cards),
                            scored=sum(c["score"] > 0 for c in cards),
                            at_cap=sum(c["score"] == 8 for c in cards),
                            entered=sum(bool(c["entry_frame"]) for c in cards),
                            idle=sum(c["active"] == 0 for c in cards))
    return totals


def difference(rows, left, right):
    changes = {"higher": [], "lower": []}
    for row in rows:
        a, b = (row["players"][r]["score"] for r in (left, right))
        if a != b:
            key = "higher" if b > a else "lower"
            changes[key].append(dict(group=row["group"], game=row["game"], title=row["title"],
                                     before=a, after=b))
    return dict(wins=len(changes["higher"]), losses=len(changes["lower"]),
                ties=len(rows) - sum(map(len, changes.values())), **changes)


def timing(rows, role):
    attempts = [x for row in rows for x in row["attempts"][role]]
    matched = [x for x in attempts if not x["change"]]
    assert len(matched) == len(rows)
    return dict(full_replays=len(matched), matched_turns=sum(a["turns"] for a in matched),
                discarded_prefixes=len(attempts) - len(rows),
                total_server_calls=sum(a["turns"] for a in attempts),
                maximum_replay_ms=max(a["timing"]["max_ms"] for a in attempts),
                replay_at_least_200_ms=sum(a["timing"]["at_least_200_ms"] for a in attempts),
                cameras=dict(Counter(row["players"][role]["camera"] for row in rows)))


def aggregate(rows):
    scores = coverage(rows)
    changes = {a + "-" + b: difference(rows, a, b) for a, b in combinations(PLAYERS, 2)}
    earlier, later = scores["r19"], scores["r24"]
    goals = dict(more_points=later["points"] > earlier["points"],
                 more_scoring_games=later["scored"] > earlier["scored"],
                 zero_lower_scores=changes["r19-r24"]["losses"] == 0)
    new = [v for r in rows for v in r["added"].values()]
    storage = {k: sum(x[k] for x in new) for k in
               ("reused", "added", "metadata_files", "archive_bytes", "standalone_bytes")}
    return dict(games=len(rows), maximum_points=len(rows) * 8, players=scores, targets=goals,
                by_type={g: coverage([r for r in rows if r["game"] == g]) for g in GAMES},
                comparisons=changes, replay={role: timing(rows, role) for role in BUILDS},
                new_runs=len(new), reused_runs=len(rows) * 2 - len(new),
                maximum_new_relay_ms=max((a["relay_ms"]["maximum"] for a in new), default=None),
                new_run_storage=storage)


def verify(benchmarks, output):
    registration = output / "registration.json"
    assert digest(registration) == REGISTRATION
    plan = read(registration)
    rows = []
    assert {p.name for p in (output / "games").iterdir()} == plan["sets"].keys()
    for group, frozen in plan["sets"].items():
        path = benchmarks / "round-entry" / group / "rematch/results.json"
        assert digest(path) == frozen["files"]["results.json"]
        original = read(path)["games"]
        folder = output / "games" / group
        assert {p.name for p in folder.iterdir()} == set(GAMES)
        for game in GAMES:
            rows.append(check_game(folder / game, group, game, original[game]))
    assert len(rows) == plan["games"] == 114
    games = []
    for row in rows:
        group, game = row["group"], row["game"]
        points = {role: player["score"] for role, player in row["players"].items()}
        games.append(dict(group=group, game=game, title=row["title"], points=points,
                          evidence=f"games/{group}/{game}/result.json"))
    return dict(registration=REGISTRATION, notebooks=plan["books"], downloaded=DOWNLOADS,
                **aggregate(rows), by_game=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("output", type=Path)
    if not __debug__:
        cli.error("Enable assertions")
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
