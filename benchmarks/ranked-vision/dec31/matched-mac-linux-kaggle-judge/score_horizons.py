"""Measure progress within the same ten-minute game at one-minute intervals."""

import argparse
import json
import math
from pathlib import Path
import sys

from compare_hosts import load_panel, traces
from judge_schedule import HERE, SAMPLES, camera_sources, digest, read, save, verify_kit


MINUTES = range(1, 11)


def normalized(value, rule, sdk):
    if value is None:
        return None
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("The game reader returned an invalid metric")
    return sdk.normalize(value, rule["reference"], rule["direction"], sdk.floor_of(rule))


def camera_readings(game, turns):
    from cave_practice import summarize
    from dungeon_feedback import counter_state
    from practice_hud import confirmed_flight_earnings
    from practice_notebook import racing_samples
    from practice_references import cash_readings
    from practice_scores import practice_score
    from race_score import summarize_races

    receipt = {"game": game}
    if game == "asteroid_capitalist":
        earnings = confirmed_flight_earnings(turns)
        values = cash_readings({"flight_earnings": earnings}, earnings.get("confirmed_dollars"))
        return {k: {"value": v, "evidence": e, "lower_bound": partial} for k, (v, e, partial) in values.items()}
    if game == "cavebots":
        samples = [dict(t=t["seconds"], frame=t["frame"], scene=t["cave_scene"], grid_frames=t["grid_frames"],
                        **({"image": t["cave_card_image"], "card": t["cave_card"]} if "cave_card" in t else {}))
                   for t in turns]
        receipt["cave_survival"] = summarize(samples)
    elif game == "blarglike":
        counters = (t["hud"] for t in turns if counter_state(t.get("hud")) is not None)
        receipt["displayed_peak"] = max(counters, key=lambda h: h["score"], default=None)
    elif game == "off_line":
        receipt["racing"] = summarize_races(racing_samples(turns))
    else:
        raise ValueError(f"Unknown published game {game}")
    result = practice_score(receipt)
    return {"observed": {k: result[k] for k in ("value", "evidence", "lower_bound")}}


def camera_curve(game, turns, rule, terminal, sdk):
    frames = [t["frame"] for t in turns]
    if (not frames or frames != sorted(set(frames)) or any(t.get("fps") != 20 or t.get("grid_frames") != 4
            or t["frame"] % 4 or not math.isclose(t["seconds"] * 20, t["frame"], abs_tol=0.01) for t in turns)):
        raise ValueError(f"Invalid decision clock in {game}")
    if frames[-1] > 12000:
        raise ValueError(f"Unexpected game duration in {game}")
    series = []
    for minute in MINUTES:
        # At an intermediate cut, the next minute's first grid point has not occurred.
        # At the final cut the organizer has also run its terminal score reader.
        prefix = [t for t in turns if t["frame"] < minute * 1200]
        missing = minute * 300 - 1 - len(prefix)
        if missing < 0:
            raise ValueError("More decisions than the organizer clock permits")
        kinds = ("highest_single_balance", "sum_across_lives") if game == "asteroid_capitalist" else ("observed",)
        values = terminal if minute == 10 else camera_readings(game, prefix)
        readings = {}
        for kind in kinds:
            row = values.get(kind)
            if row is None:
                readings[kind] = dict(raw=None, normalized=None, evidence="no reading", lower_bound=False)
                continue
            score = normalized(row["value"], rule, sdk)
            if minute == 10 and score != row["normalized"]:
                raise ValueError(f"Terminal {game}/{kind} normalization differs from its receipt")
            readings[kind] = dict(raw=row["value"], normalized=score, evidence=row["evidence"],
                                  lower_bound=bool(row["lower_bound"] or missing))
        series.append(dict(minute=minute, decisions=len(prefix), missing_grid_points=missing, readings=readings))
    return series


def substitute_curve(row, sdk):
    render = row["render"]
    final = row["readings"].get("observed", dict(value=None, normalized=None, lower_bound=True, evidence="no reading"))
    samples = render.get("best_by_minute", [])
    if len(samples) > 10:
        raise ValueError(f"Too many minute buckets in {row['game']}")
    menu_zero = (row["status"] == "ok" and row["game_seconds"] == 600 and not final["lower_bound"]
                 and final["normalized"] == 0 and final["value"] is None
                 and set(render.get("state_s", {})) == {"menu"})
    series = []
    for minute in MINUTES:
        if minute == 10:
            raw, value = final["value"], final["normalized"]
            if raw is not None and value is not None and normalized(raw, row["scoring"], sdk) != value:
                raise ValueError(f"Terminal {row['game']} normalization differs from the organizer")
            evidence = final["evidence"]
        else:
            raw = samples[minute - 1] if minute <= len(samples) else None
            value = normalized(raw, row["scoring"], sdk)
            evidence = "organizer best sampled in game minute" if raw is not None else "no sampled value"
            if raw is None and menu_zero:
                value, evidence = 0.0, "completed episode on the opening menu"
        series.append(dict(minute=minute, readings={"observed": dict(raw=raw, normalized=value,
                           lower_bound=final["lower_bound"], evidence=evidence)}))
    return series


def public_practice(directory, registration, sdk):
    support = read(directory / "other-public-games/verified-measurements.json")
    road = read(directory / "road-comparison.json")["sdcp"]
    checks = {r["game"]: r for r in support["games"]}
    rows = {}
    for game in SAMPLES:
        folder = directory / ("sdcp-road-run" if game == "off_line" else "other-public-games/games/" + game)
        path, ledger = folder / "practice.json", folder / "turns.jsonl"
        check = road if game == "off_line" else checks[game]
        receipt = read(path)
        if (digest(path) != check["practice_sha256"] or receipt["game"] != game or receipt["game_s"] != 600
                or receipt["seed"] != check["seed"] or receipt["notebook_sha256"] != support["practice_notebook_sha256"]
                or any(receipt[k] for k in ("wall_capped_s", "refused", "dropped", "agent_errors"))):
            raise ValueError(f"The {game} episode differs from the verified ten-minute practice")
        turns = [json.loads(line) for line in ledger.read_bytes().splitlines()]
        if len(turns) != receipt["steps"] or (game != "off_line" and digest(ledger) != check["turns_sha256"]):
            raise ValueError(f"The {game} camera ledger differs from the verified episode")
        target = registration["registry"]["games"][game]["scoring"]
        terminal = receipt["practice_reference"]["comparisons"]
        recorded_rule = receipt["practice_reference"]["rule"]
        if (any(recorded_rule[k] != target[k] for k in ("metric", "direction", "reference"))
                or sdk.floor_of(recorded_rule) != sdk.floor_of(target)):
            raise ValueError(f"The registered {game} scoring rule changed")
        if game == "off_line":
            peak = camera_readings(game, turns)["observed"]["value"]
            photo = check["peak_picture"]
            if (road["notebook"] != support["practice_notebook_sha256"] or peak != check["camera_score"]
                    or peak != terminal["observed"]["value"] or digest(folder / photo["image"]) != photo["sha256"]):
                raise ValueError("The Off Line score differs from its peak picture or confirmed ledger")
        rows[game] = dict(group="published", seed=receipt["seed"], receipt=digest(path), ledger=digest(ledger),
                          minutes=camera_curve(game, turns, target, terminal, sdk))
    return dict(source="matched public controller practice", ranked_notebook=support["ranked_notebook_sha256"],
                practice_notebook=support["practice_notebook_sha256"], games=rows)


def audited_panel(folder, registration_path, sdk):
    report, audit = load_panel(folder)
    registration = read(registration_path)
    if (report["requested_game_seconds"] != 600 or report["registration_sha256"] != digest(registration_path)
            or digest(folder / "participant.ipynb") != report["notebook_sha256"]):
        raise ValueError("Horizon measurements require a matching ten-minute audited panel")
    rows = {}
    for row in report["per_game"]:
        game = row["game"]
        if (game in rows or row["scoring"] != registration["registry"]["games"][game]["scoring"]
                or row["seed"] is not None and row["seed"] != registration["seeds"][game]):
            raise ValueError(f"Duplicate or unmatched game {game}")
        entry = rows[game] = dict(group=row["group"], seed=row["seed"])
        if (row["status"] != "ok" or row["seed"] is None or row["game_seconds"] != 600 or row["retry"]
                or row["render"].get("wall_capped_s") is not None
                or row.get("camera_reader_error") or row["refused"] or row["dropped"] or row["agent_errors"]
                or (game in SAMPLES and row["recorded_decisions"] != row["steps"])):
            entry.update(minutes=None, reason="incomplete, retried or unreliable episode")
        elif game in SAMPLES:
            directory, turns, _ = traces(folder, game)
            if len(turns) != row["recorded_decisions"]:
                raise ValueError(f"Camera ledger length differs for {game}")
            entry.update(ledger=digest(directory / "turns.jsonl"),
                         minutes=camera_curve(game, turns, row["scoring"], row["readings"], sdk))
        else:
            entry["minutes"] = substitute_curve(row, sdk)
    if rows.keys() != registration["registry"]["games"].keys():
        raise ValueError("The panel does not cover the registered sixteen games")
    return dict(source="audited full-duration local judge", practice_notebook=report["notebook_sha256"],
                judged_report=audit["report_sha256"], games=rows)


def summaries(rows):
    result = {}
    for group in ("published", "substitute"):
        games = {g: r for g, r in rows.items() if r["group"] == group}
        if not games:
            continue
        scenarios = ("highest_single_balance", "sum_across_lives") if "asteroid_capitalist" in games else ("observed",)
        result[group] = {}
        for scenario in scenarios:
            curve = []
            for minute in MINUTES:
                observed, missing, bounds = [], [], []
                for game, row in games.items():
                    kind = scenario if game == "asteroid_capitalist" else "observed"
                    item = row["minutes"][minute - 1]["readings"][kind] if row["minutes"] else {}
                    score = item.get("normalized")
                    if score is None:
                        missing.append(game)
                        bounds.append((0.0, 1.0))
                    else:
                        observed.append(score)
                        bounds.append((score, 1.0 if item["lower_bound"] else score))
                curve.append(dict(minute=minute, games=len(games), measured=len(observed), missing=missing,
                                  observed_contribution=math.fsum(observed) / 16 if not missing else None,
                                  contribution_bounds=[math.fsum(b[j] for b in bounds) / 16 for j in (0, 1)]))
            result[group][scenario] = curve
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--public-practice", type=Path)
    inputs.add_argument("--panel", type=Path)
    for field in ("kit", "runner", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--registration", type=Path, default=HERE / "judge-registration.json")
    args = parser.parse_args()
    registration = read(args.registration)
    verify_kit(args.kit, registration)
    if camera_sources(args.runner.parent) != read(HERE / "judge-camera-sources.json"):
        raise ValueError("Camera readers differ from the registered sources")
    sys.path[:0] = [str(args.kit.resolve()), str(args.runner.parent.resolve())]
    from gga import scoring
    result = (public_practice(args.public_practice, registration, scoring) if args.public_practice
              else audited_panel(args.panel, args.registration, scoring))
    result.update(registration=digest(args.registration), analysis=digest(Path(__file__)),
                  components=summaries(result["games"]),
                  interpretation="Each cut uses the same ten-minute trajectory. Earlier cuts use observed camera "
                                 "readings or the organizer's minute samples. The final cut uses the terminal receipt. "
                                 "Contribution bounds cover missing and lower-bound readings on these practice games.")
    if args.output.exists():
        if read(args.output) != result:
            raise ValueError("The saved horizon analysis differs from its sources")
    else:
        save(args.output, result)
    print(args.output, len(result["games"]), "games")


if __name__ == "__main__":
    main()
