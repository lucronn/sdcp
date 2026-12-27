"""Recalculate the decision from the eight retained scorecards and player traces."""
from argparse import ArgumentParser
import json

from games import CASES, HERE, complete, read


HOSTS = {"mac": ("prior-gap", "new-gap", "new-tile"), "ubuntu": tuple(CASES)}
ROLES = ("selected", "trial")


def checked_trace(row, trace):
    assert trace["matching_decisions"] == row["turns"]
    checks = trace["comparisons"]
    assert checks and trace["shorter_routes"] == [step for step in checks if step["changed"]]
    last = 0
    for step in checks:
        assert last < step["frame"] <= row["turns"] * 4 and step["frame"] % 4 == 0
        assert sorted(step["board"]) == list(range(16))
        assert 0 <= step["new_moves"] <= step["old_moves"]
        assert step["changed"] == (step["new_moves"] < step["old_moves"])
        last = step["frame"]
    first = checks[0]
    assert first["board"] == row["first_swap"]["after"]
    assert first["frame"] == row["first_swap"]["frame"]
    saved = sum(step["old_moves"] - step["new_moves"] for step in checks)
    assert 1 + first["old_moves"] - saved == row["confirmed_swaps"]
    return first


def checked_pair(case, game, trace, players):
    width, height, shuffle, direction, seconds = CASES[case]
    assert (game["columns"], game["rows"], game["shuffle"]) == (width, height, shuffle)
    assert game["case"] == case and game["seconds"] == seconds
    assert game["scored_from_original_pictures"] and set(game["runs"]) == set(ROLES)
    selected, trial = [game["runs"][role] for role in ROLES]
    assert game["identical_opening"] and selected["initial"] == trial["initial"]
    assert selected["first_picture"] == trial["first_picture"]
    assert sorted(trial["initial"]) == list(range(16))
    for role, row in game["runs"].items():
        assert row["notebook"] == players[role]["notebook"]
        assert row["preference"] == direction and row["role"] == role
        assert complete(row) and row["complete"]
        assert row["input_timeouts"] == row["replies_over_200_ms"] == 0
        assert 0 < row["maximum_reply_ms"] <= 200
        assert 0 < row["won_s"] <= seconds
        assert 0 < row["confirmed_swaps"] <= row["tools"]["press_key"]
    assert game["passed"]
    first = checked_trace(trial, trace)
    assert selected["first_swap"] == trial["first_swap"]
    return dict(shuffle=shuffle, arrow_moves=direction, first_check=first["frame"],
                trial_plan=dict(before=first["old_moves"], after=first["new_moves"]),
                slides=[selected["confirmed_swaps"], trial["confirmed_swaps"]],
                finish_s=[selected["won_s"], trial["won_s"]])


def total(rows, field):
    return [round(sum(row[field][i] for row in rows), 3) for i in (0, 1)]


def assess(scores, traces, selected_traces):
    players = read(HERE / "builds.json")
    assert set(scores) == set(traces) == set(selected_traces) == set(HOSTS)
    assert players["trial"] == read(HERE / "package.json")
    assert players["selected"]["notebook"] == read(HERE / "release.json")["notebook"]
    pairs, fresh, games = {}, {}, []
    for host, cases in HOSTS.items():
        assert set(scores[host]) == set(traces[host]) == set(selected_traces[host]) == set(cases)
        pairs[host] = {}
        for case in cases:
            score = scores[host][case]
            games.extend(score["runs"].values())
            row = checked_pair(case, score, traces[host][case], players)
            first = checked_trace(score["runs"]["selected"], selected_traces[host][case])
            row["selected_plan"] = dict(before=first["old_moves"], after=first["new_moves"])
            pairs[host][case] = row
        unseen = [pairs[host][key] for key in ("new-gap", "new-tile")]
        fresh[host] = dict(slides=total(unseen, "slides"), finish_s=total(unseen, "finish_s"))

    prior = [row for case, row in pairs["ubuntu"].items() if case.startswith("prior-")]
    historical = dict(slides=total(prior, "slides"), finish_s=total(prior, "finish_s"))
    regressions = []
    for host, results in pairs.items():
        for case, row in results.items():
            if any(row[key][1] > row[key][0] for key in ("slides", "finish_s")):
                regressions.append([host, case])
    criteria = dict(
        prior_under_200=historical["slides"][1] < 200,
        earlier_plan=any(row["trial_plan"]["after"] < row["trial_plan"]["before"] for row in prior),
        fresh_gain=all(result["slides"][1] < result["slides"][0] for result in fresh.values()),
        no_regressions=not regressions,
    )
    totals = {key: sum(game[key] for game in games)
              for key in ("camera_frames", "turns", "clean_observed_receipts", "input_timeouts")}
    totals["maximum_reply_ms"] = max(game["maximum_reply_ms"] for game in games)
    for role, replays in (("selected", selected_traces), ("trial", traces)):
        totals[f"{role}_replies_replayed"] = sum(
            data["matching_decisions"] for host in replays.values() for data in host.values()
        )
    return dict(selected=players["selected"]["notebook"], trial=players["trial"]["notebook"],
                prior_ubuntu=historical, fresh=fresh, pairs=pairs, totals=totals, regressions=regressions,
                criteria=criteria, passed=all(criteria.values()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if not __debug__:
        parser.error("Enable assertions when checking results")
    args = parser.parse_args()
    result = assess(read(HERE / "scores.json"), read(HERE / "traces.json"),
                    read(HERE / "selected_traces.json"))
    if args.check:
        assert result == read(HERE / "results.json")
        print("Reproduced", result["totals"], result["criteria"])
    else:
        print(json.dumps(result, indent=2, allow_nan=False))
