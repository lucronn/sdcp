"""Read SDCP practice measurements without interpreting local gateway zeroes as scores."""

from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import fmean

from splits import normalize, SPLIT_SIZE


UNITS = {"blarglike": "points", "off_line": "points",
         "cavebots": "seconds", "asteroid_capitalist": "dollars"}
CASH = "asteroid_capitalist"
SCENARIOS = ("highest_single_balance", "sum_across_lives")


def read(path):
    return json.loads(Path(path).read_bytes())


def digest(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("missing or invalid SHA-256")
    return value


def opening(data, side="trial"):
    """The paired stock check records a 30 second window at 5 decisions/s."""
    if side not in ("trial", "installed"):
        raise ValueError("expected trial or installed")
    run = data["runs"]["challenger" if side == "trial" else "scored_copy"]
    if run["input_timeouts"] != 0:
        raise ValueError("timed out sample")
    games = {}
    for game, pair in data["comparison"].items():
        row = pair[side]
        relay = run["relay_ms"][game]
        if (row["clean"] is not True or row["turns"] != 149
                or relay["count"] != 149 or relay["receipts"] != 148):
            raise ValueError(f"{game}: incomplete 30 second measurement")
        fields = ("seed", "turns", "value", "unit", "evidence", "lower_bound")
        games[game] = {key: row[key] for key in fields}
    # Both stock circuits use verify_stock.py's fixed date and seed salt.
    return {"notebook": digest(run["notebook"]), "seconds": 30, "games": games,
            "practice_date": "2026-12-23", "practice_seed_salt": "selected-entry-dec23",
            "source_sha256": [digest(run["practice_sha256"])]}


def measure(paths, rules):
    """Compact one circuit or four single-game practice.json files for publication."""
    games, sources = {}, []
    conditions = set()
    for path in paths:
        content = Path(path).read_bytes()
        sources.append(sha256(content).hexdigest())
        data = json.loads(content)
        for episode in data.get("episodes", [data]):
            game = episode["game"]
            if game in games or game not in UNITS:
                raise ValueError(f"{game}: duplicate or unknown game")
            notebook = digest(episode["notebook_sha256"])
            seconds = episode["minutes"] * 60
            conditions.add((notebook, seconds, episode.get("practice_date"),
                            episode.get("practice_seed_salt")))
            ref = episode["practice_reference"]
            grid = episode["decision_grid"]
            if (data["notebook_sha256"] != notebook or ref["game"] != game
                    or ref["rule"] != rules[game] or ref["complete"] is not True
                    or episode.get("practice_racing_layout") is not None
                    or episode.get("practice_game_labels") == "withheld"
                    or episode["wall_capped_s"] is not None
                    or abs(episode["game_s"] - seconds) > 0.25
                    or grid["first_frame"] != 4 or grid["grid_frames"] != 4
                    or grid["unobserved_points"] != 0 or grid["observed_points"] != episode["steps"]
                    or any(episode[key] != 0 for key in ("agent_errors", "dropped", "refused"))):
                raise ValueError(f"{game}: incomplete or incompatible practice run")
            readings = ref["comparisons"]
            result = readings["sum_across_lives" if game == CASH else "observed"]
            row = {key: result[key] for key in ("value", "evidence", "lower_bound")}
            row.update(seed=episode["seed"], turns=episode["steps"], unit=ref["unit"])
            if game == CASH:
                single = readings["highest_single_balance"]
                row["highest_single_balance"] = single["value"]
                row["single_lower_bound"] = single["lower_bound"]
            for reading in readings.values():
                if normalize(reading["value"], rules[game]) != reading["normalized"]:
                    raise ValueError(f"{game}: organizer score mismatch")
            games[game] = row
    if len(conditions) != 1:
        raise ValueError("mixed notebooks, clocks or seed salts")
    notebook, seconds, date, salt = conditions.pop()
    panel = {"notebook": notebook, "seconds": seconds, "games": games, "practice_date": date,
             "practice_seed_salt": salt, "source_sha256": sorted(sources)}
    summarize(panel, rules)
    return panel


def summarize(panel, rules):
    """Keep both cash interpretations and all lower-bound flags visible."""
    games = panel["games"]
    seconds = panel["seconds"]
    if set(games) != UNITS.keys() or set(rules) != UNITS.keys():
        raise ValueError("all four sample games and reference rules required")
    if seconds not in (30, 600) or not panel["source_sha256"]:
        raise ValueError("expected measured 30 or 600 second runs")
    sources = panel["source_sha256"]
    if not isinstance(sources, list) or len({digest(source) for source in sources}) != len(sources):
        raise ValueError("expected distinct practice digests")
    values = {}
    for game, row in games.items():
        if (row["unit"] != UNITS[game] or type(row["seed"]) is not int
                or not 0 <= row["seed"] < 2**32 or row["turns"] != seconds * 5 - 1
                or type(row["lower_bound"]) is not bool or not row["evidence"]):
            raise ValueError(f"{game}: invalid units, seed, cadence or evidence")
        value = row["value"]
        if game == "cavebots" and type(value) in (int, float):
            if not 0 <= value <= seconds:
                raise ValueError("cavebots: survival outside the measured game window")
            # The visible survival counter credits completed seconds.
            value = math.floor(value)
        values[game] = normalize(value, rules[game])
    scenarios = {}
    for scenario in SCENARIOS:
        normalized = values.copy()
        bounds = {game for game, row in games.items() if row["lower_bound"]}
        if scenario == "highest_single_balance":
            if "highest_single_balance" not in games[CASH]:
                continue
            cash = games[CASH]
            if cash["highest_single_balance"] > cash["value"]:
                raise ValueError("single balance exceeds total earnings")
            normalized[CASH] = normalize(cash["highest_single_balance"], rules[CASH])
            if cash["single_lower_bound"]:
                bounds.add(CASH)
        scenarios[scenario] = {"normalized": normalized, "lower_bounds": sorted(bounds),
                               "sample_mean": fmean(normalized.values()),
                               "weighted_observation": math.fsum(normalized.values()) / SPLIT_SIZE}
    return {"notebook": digest(panel["notebook"]), "seconds": seconds,
            "seeds": {game: row["seed"] for game, row in games.items()},
            "practice_date": panel.get("practice_date"), "seed_salt": panel.get("practice_seed_salt"),
            "source_sha256": panel["source_sha256"], "scenarios": scenarios}


def compare(candidate, anchor):
    for key in ("seconds", "seeds", "practice_date", "seed_salt"):
        if candidate[key] != anchor[key]:
            raise ValueError(f"unmatched {key} in paired samples")
    differences = {}
    for name, current in candidate["scenarios"].items():
        if name not in anchor["scenarios"]:
            continue
        previous = anchor["scenarios"][name]
        delta = {game: (current["normalized"][game] - previous["normalized"][game]) / SPLIT_SIZE
                 for game in UNITS}
        # Two observed minima do not identify a gain, even if they differ.
        uncertain = set(previous["lower_bounds"]) | set(current["lower_bounds"])
        usable = math.fsum(change for game, change in delta.items() if game not in uncertain)
        public = anchor["public_score"]
        residual = public - previous["weighted_observation"]
        headroom = math.fsum(1 - previous["normalized"][game] for game in previous["lower_bounds"])
        # Public results are reported to three decimal places.
        feasible = -0.0005 <= residual <= (12 + headroom) / SPLIT_SIZE + 0.0005
        differences[name] = {
            "observed_changes_over_16": delta, "proxy_only": sorted(uncertain),
            "eligible_change_over_16": usable,
            "if_other_results_held": min(1.0, max(0.0, public + usable)) if feasible else None,
            "ranked_minus_observed": residual, "compatible_with_split": feasible,
        }
    return {"ref": anchor["ref"], "scenarios": differences}
