"""Evaluate cumulative practice scores at frozen, leave-one-title-out clock predictions."""

from argparse import ArgumentParser
from fractions import Fraction
from hashlib import file_digest
import json
from math import ceil, isfinite
from pathlib import Path
from statistics import fmean
import sys
from tempfile import TemporaryDirectory


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def save(path, record):
    data = (json.dumps(record, indent=2, allow_nan=False) + "\n").encode()
    if not path.exists():
        with TemporaryDirectory(dir=path.parent) as tmp:
            staged = Path(tmp) / path.name
            staged.write_bytes(data)
            try:
                path.hardlink_to(staged)
            except FileExistsError:
                pass
    if path.read_bytes() != data:
        raise ValueError(f"The existing evaluation differs at {path}")


def number(value):
    return type(value) in (int, float) and isfinite(value)


def readable(row):
    return row["status"] == "ok" and not any(row["render"].get(k) for k in ("reader_lost", "observer_failures"))


def menu_zero(row):
    return (row["state"] == "menu" and row["raw"] is None and row["normalized"] == 0
            and set(row["render"].get("state_s", {})) == {"menu"}
            and all(v is None for v in row["render"].get("best_by_minute", [])))


def terminal_score(row):
    if not readable(row) or not (number(row["normalized"]) and 0 <= row["normalized"] <= 1):
        return {"raw": None, "normalized": None}
    if number(row["raw"]) or menu_zero(row):
        return dict(raw=row["raw"], normalized=row["normalized"])
    return {"raw": None, "normalized": None}


def score_interval(row, predicted_seconds, fps, scoring):
    if not (number(predicted_seconds) and predicted_seconds >= 0 and type(fps) is int and fps > 0):
        raise ValueError("The predicted horizon must be finite and the game clock positive")
    cutoff_frame = int(Fraction(str(predicted_seconds)) * fps)
    cutoff = Fraction(cutoff_frame, fps)
    render = row["render"]
    played = render.get("game_s")
    if not number(played) or played < 0:
        raise ValueError("The local episode has no valid clock")
    played = Fraction(str(played))
    terminal = terminal_score(row)
    covered = cutoff <= played
    result = dict(cutoff_frame=cutoff_frame, cutoff_s=float(cutoff), local_seconds=float(played), horizon_covered=covered)
    if not readable(row):
        return result | dict(evidence="unreadable", raw=None, normalized=[0.0, 1.0])
    if menu_zero(row) and covered:
        return result | dict(evidence="menu", raw=None, normalized=[0.0, 0.0])

    spec = row["reference"]
    direction = spec["direction"]
    if direction not in ("maximize", "minimize"):
        raise ValueError("Only cumulative maximum and minimum scores can be bracketed")
    maxima = direction == "maximize"
    minutes = render.get("best_by_minute", [])
    if not isinstance(minutes, list) or len(minutes) > played // 60 + 1:
        raise ValueError("Minute score coverage extends after the recorded clock")
    values = [(i, v) for i, v in enumerate(minutes) if v is not None]
    known = [v for _, v in values] + ([terminal["raw"]] if terminal["raw"] is not None else [])
    if (any(not number(v) or (not maxima and v <= 0) for v in known)
            or any((a > b if maxima else a < b) for a, b in zip(known, known[1:]))):
        raise ValueError("The retained best scores do not follow the registered aggregation")

    def norm(value):
        return scoring.normalize(value, spec["reference"], direction, scoring.floor_of(spec))

    raw_terminal = terminal["raw"]
    if raw_terminal is not None and not abs(norm(raw_terminal) - terminal["normalized"]) < 1e-9:
        raise ValueError("The terminal reading differs from the registered normalization")
    if cutoff == played and raw_terminal is not None:
        return result | dict(evidence="terminal", raw=[raw_terminal, raw_terminal],
                             normalized=[terminal["normalized"], terminal["normalized"]])

    # The last sample in the current minute can precede a cutoff inside that minute.
    # At an exact minute boundary the new bucket starts at the cutoff itself.
    before = next((v for i, v in reversed(values) if i < cutoff // 60), None)
    after = next((v for i, v in values if i >= ceil(cutoff / 60)), None) if covered else None
    if covered:
        after = after if after is not None else raw_terminal
    else:
        before = known[-1] if known else None
    raw = [before, after] if maxima else [after, before]
    normalized = [norm(before) if before is not None else 0.0, norm(after) if after is not None else 1.0]
    evidence = "incomplete_horizon" if not covered else "missing_bracket" if None in raw else "minute_bracket"
    return result | dict(evidence=evidence, raw=None if raw == [None, None] else raw, normalized=normalized,
                         score_samples=dict(earlier=before, later=after))


def rows(report):
    games = {r["game"]: r for r in report["per_game"]}
    if len(games) != len(report["per_game"]):
        raise ValueError("A score report repeats a title")
    return games


def predict(clock, local, registration, registration_hash, scoring):
    episodes = rows(local)
    games = set(episodes)
    if (local["registration"] != registration_hash or local["notebook"] != clock["notebook"]
            or games != set(registration["games"]) or len(clock["predictions"]) != len(games)
            or {p["game"] for p in clock["predictions"]} != games):
        raise ValueError("Clock folds and local scores name different scenes or players")
    predictions = []
    for fold in clock["predictions"]:
        game = fold["game"]
        episode = episodes[game]
        cutoff = fold["predicted_game_s"]["ubuntu_calibrated"]
        if (len(fold["fitted_on"]) != len(games) - 1 or set(fold["fitted_on"]) != games - {game}
                or not episode["seed"] == fold["seed"] == registration["seeds"][game]
                or fold["budget_s"] != local["game_seconds"] or not number(cutoff) or not 0 <= cutoff <= fold["budget_s"]):
            raise ValueError(f"The frozen Ubuntu training fold differs for {game}")
        predictions.append(dict(game=game, seed=episode["seed"], reference=episode["reference"],
                                fitted_on=fold["fitted_on"], predicted_game_s=cutoff,
                                adjusted=score_interval(episode, cutoff, registration["clock_hz"], scoring),
                                terminal=terminal_score(episode)))
    return dict(numbered=clock["full_kernel"], notebook=local["notebook"], registration=registration_hash,
                held_out_scores=clock["source"]["full"], requested_seconds=local["game_seconds"], predictions=predictions)


def error(bounds, point):
    if bounds is None or point is None:
        return None
    low, high = bounds
    distance = max(0.0, 0.0 if low is None else low - point, 0.0 if high is None else point - high)
    width = high - low if low is not None and high is not None else None
    return dict(contains=distance == 0, distance=distance,
                midpoint_absolute_error=None if width is None else abs((low + high) / 2 - point), width=width)


def evaluate(forecast, hosted):
    actual = rows(hosted)
    if (hosted["notebook"] != forecast["notebook"] or hosted["registration"] != forecast["registration"]
            or hosted["game_seconds"] != forecast["requested_seconds"]
            or set(actual) != {p["game"] for p in forecast["predictions"]}):
        raise ValueError("The independently recorded outcome differs from the forecasted panel")
    pairs = []
    for p in forecast["predictions"]:
        game = p["game"]
        target = actual[game]
        if target["seed"] != p["seed"] or target["reference"] != p["reference"]:
            raise ValueError(f"The held-out seed or scoring rule changed for {game}")
        result = terminal_score(target)
        pairs.append(p | dict(actual=result, actual_game_s=target["render"].get("game_s"),
                              adjusted_errors={k: error(p["adjusted"][k], result[k]) for k in result},
                              terminal_errors={k: None if None in (result[k], p["terminal"][k]) else abs(
                                  result[k] - p["terminal"][k]) for k in result}))
    common = [p for p in pairs if p["adjusted_errors"]["normalized"] is not None
              and p["terminal_errors"]["normalized"] is not None]
    normalized = [p["adjusted_errors"]["normalized"] for p in common]
    raw = [p["adjusted_errors"]["raw"] for p in pairs if p["adjusted_errors"]["raw"] is not None]
    clocks = [p for p in pairs if number(p["actual_game_s"])]
    return dict(scope="Retrospective application of the sealed leave-one-title-out Ubuntu clock corrections.",
                games=pairs, summary=dict(
                    total=len(pairs), local_horizons_covered=sum(p["adjusted"]["horizon_covered"] for p in pairs),
                    raw=dict(evaluated=len(raw), covered=sum(e["contains"] for e in raw), exact=sum(e["width"] == 0 for e in raw)),
                    normalized=dict(paired=len(common), covered=sum(e["contains"] for e in normalized),
                        exact=sum(e["width"] == 0 for e in normalized), informative=sum(e["width"] < 1 for e in normalized),
                        interval_mean_distance=fmean(e["distance"] for e in normalized) if common else None,
                        midpoint_mae=fmean(e["midpoint_absolute_error"] for e in normalized) if common else None,
                        unadjusted_terminal_mae=fmean(p["terminal_errors"]["normalized"] for p in common) if common else None),
                    clock_mae=fmean(abs(p["predicted_game_s"] - p["actual_game_s"]) for p in clocks) if clocks else None,
                    unadjusted_clock_mae=fmean(abs(p["adjusted"]["local_seconds"] - p["actual_game_s"])
                                               for p in clocks) if clocks else None))


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, fields in (("forecast", ("clock", "local", "registration", "kit", "output")),
                         ("evaluate", ("forecast", "hosted", "collection", "output"))):
        mode = commands.add_parser(name)
        for field in fields:
            mode.add_argument(field, type=Path)
    args = parser.parse_args()
    if args.command == "forecast":
        registration = read(args.registration)
        for source in ("gga/__init__.py", "gga/scoring.py", "gga/spec.py"):
            if digest(args.kit / source) != registration["organizer"]["files"][source]:
                raise ValueError(f"Score normalization source differs at {source}")
        sys.path.insert(0, str(args.kit.resolve()))
        from gga import scoring

        result = predict(read(args.clock), read(args.local), registration, digest(args.registration), scoring)
        result.update(clock_sha256=digest(args.clock), local_sha256=digest(args.local), method_sha256=digest(Path(__file__)))
    else:
        forecast, collection = read(args.forecast), read(args.collection)
        if (forecast["numbered"] != collection["numbered"]
                or not digest(args.hosted) == collection["scores"] == forecast["held_out_scores"]
                or forecast["method_sha256"] != digest(Path(__file__))):
            raise ValueError("The frozen forecast and numbered score archive differ")
        result = evaluate(forecast, read(args.hosted))
        result.update(numbered=collection["numbered"], forecast_sha256=digest(args.forecast),
                      collection_sha256=digest(args.collection), hosted_sha256=digest(args.hosted))
    save(args.output, result)
    print(json.dumps(result.get("summary", {"predicted_titles": len(result.get("predictions", []))}), indent=2))


if __name__ == "__main__":
    main()
