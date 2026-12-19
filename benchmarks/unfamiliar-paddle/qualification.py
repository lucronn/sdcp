"""Summarize game outcomes and the evidence available for selecting the notebook."""

import json
from pathlib import Path
import re

from cave_prefix import verify_archived

HERE = Path(__file__).resolve().parent


def check():
    def read(file):
        return json.loads((HERE / file).read_bytes())

    short = read("short-identity.json")["candidate"]
    external = read("external.json")
    boards = read("boards.json")
    long = read("extended.json")
    circuits = read("circuits.json")
    routes = read("routes.json")
    replays = read("actions.json")
    prefixes = verify_archived()
    assert routes["notebook"] == short
    counts = {}
    for host in ("mac", "linux"):
        log = (HERE / "suites" / (host + ".txt")).read_text()
        match = re.search(r"^Ran (\d+) tests in [\d.]+s\s+OK\s*\Z", log, re.M)
        assert match
        counts[host] = int(match[1])
    outcome_keys = {
        "off_line": "points",
        "blarglike": "points",
        "cavebots": "paid_buildings",
        "asteroid_capitalist": "dollars",
    }
    host_results = {}
    for host, runs in circuits.items():
        base = runs["control"]
        trial = runs["short"]
        assert trial["served"]["notebook"] == short
        results = {}
        for game, field in outcome_keys.items():
            old = base["games"][game]
            new = trial["games"][game]
            results[game] = dict(
                measure=field,
                control=old["outcome"][field],
                candidate=new["outcome"][field],
                same_or_higher=new["outcome"][field] >= old["outcome"][field],
                turns=[old["turns"], new["turns"]],
            )
        host_results[host] = dict(
            tests=counts[host],
            games=results,
            cave_last_scene=[
                r["games"]["cavebots"]["outcome"]["last_scene"] for r in (base, trial)
            ],
            all_game_turns=[base["turns"], trial["turns"]],
        )
    criteria = {
        "both_external_returns_improved": all(
            len(v["short"]["returns"]) > len(v["baseline"]["returns"])
            for v in external.values()
        ),
        "right_edge_passes_reduced": len(external["pong"]["short"]["beyond_paddle"])
        < len(external["pong"]["baseline"]["beyond_paddle"]),
        "both_primary_program_replacement_counts_zero": all(
            v["short"]["replaced"] == 0 for v in external.values()
        ),
        "breakout_board_clear_with_lives_left": any(
            e["cause"] == "last brick" and e["previous_lives"] >= 1
            for e in boards["short"]["resets"]
        ),
        "longer_breakout_boards_cleared_no_lower": sum(
            r["cause"] == "last brick"
            for r in long["breakout"]["short"]["board"]["resets"]
        )
        >= sum(
            r["cause"] == "last brick"
            for r in long["breakout"]["baseline"]["board"]["resets"]
        ),
        "longer_visible_right_edge_passes_no_higher": len(
            long["pong"]["short"]["pass_times"]
        )
        <= len(long["pong"]["baseline"]["pass_times"]),
        "both_suites_passed": counts["mac"] == counts["linux"] == 350,
        "both_notebooks_reproduced_all_three_cave_openings": prefixes
        == {"control": 18, "trial": 18, "short": 18},
        "public_sample_controller_paths_unchanged": set(
            routes["changed_existing_methods"]
        )
        == {"UnfamiliarGame.configure", "UnfamiliarGame.decide"}
        and all(
            all(not s.startswith("UnfamiliarGame.") for s in r["entered"])
            for rows in routes["pictures"].values()
            for r in rows
        ),
        "actual_primary_replies_reproduced": sum(
            x["original_actions"] for x in replays.values()
        )
        == 894,
        "mac_four_games_picture_and_move_identical": all(
            v["same_picture"] == v["same_move"] == v["common"] == 149
            for v in circuits["mac"]["short"]["versus_control"].values()
        ),
        "no_errors_refusals_or_drops_in_either_short_circuit": all(
            not any(r[k] for k in ("errors", "refused", "dropped"))
            for runs in circuits.values()
            for r in runs["short"]["games"].values()
        ),
        "sample_outcomes_on_both_hosts_preserved": all(
            all(g["same_or_higher"] for g in host["games"].values())
            and host["cave_last_scene"][0] == host["cave_last_scene"][1]
            for host in host_results.values()
        ),
    }
    return dict(
        candidate=short,
        criteria=criteria,
        first_circuit_comparison_supports_selection=all(criteria.values()),
        selection_supported=all(criteria.values()),
        hosts=host_results,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
