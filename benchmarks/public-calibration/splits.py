"""Score complete Generalist Gaming Agent splits from supplied measurements."""

import math
from statistics import fmean


SPLIT_SIZE = 16


def _number(value, field):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{field} must be a finite number")
    return value


def normalize(value, rule):
    """Apply the organizer's raw metric rule once, including its idle floor."""
    if not isinstance(rule, dict):
        raise ValueError("a raw measurement needs a scoring rule")
    value = _number(value, "value")
    reference = _number(rule.get("reference"), "reference")
    direction = rule.get("direction", "maximize")
    floors = [_number(rule[key], key) for key in ("floor", "idle") if rule.get(key) is not None]
    if direction == "maximize":
        floor = max(floors, default=0)
        if reference <= floor:
            raise ValueError("reference must exceed the effective floor")
        fraction = (value - floor) / (reference - floor)
    elif direction == "minimize":
        fraction = reference / value if value > 0 else 0.0
    else:
        raise ValueError("direction must be maximize or minimize")
    return min(1.0, max(0.0, fraction))


def _score(row, gateway):
    status = row.get("status", "ok")
    if not isinstance(status, str):
        raise ValueError("invalid result status")
    if status == "skipped" or status.startswith("skipped:"):
        if row.get("value") is not None or row.get("score") is not None:
            raise ValueError("a skipped game cannot have a measurement")
        if _number(row.get("normalized_score", 0), "normalized_score") != 0:
            raise ValueError("a skipped game must score zero")
        return 0.0

    if "value" in row or "rule" in row:
        if gateway or "normalized_score" in row or "score" in row:
            raise ValueError("ambiguous raw and normalized measurements")
        return normalize(row.get("value"), row.get("rule"))

    # The gateway's score already uses the human reference. The local practice
    # gateway also emits normalized_score=0 for an unavailable reading.
    if (gateway or "score" in row) and row.get("score") is None:
        raise ValueError("unscored gateway placeholder")
    result = _number(row.get("normalized_score"), "normalized_score")
    if not 0 <= result <= 1:
        raise ValueError("normalized_score must be between zero and one")
    if "score" in row:
        score = _number(row["score"], "score")
        if result != min(1.0, max(0.0, score)):
            raise ValueError("normalized_score disagrees with gateway score")
    return result


def score_splits(data, membership=None):
    """Average each full split. Supply game_id -> split for gateway run details."""
    gateway = isinstance(data, dict)
    rows = data.get("per_game_results") if gateway else data
    if not isinstance(rows, list) or not rows:
        raise ValueError("supply game rows or gateway per_game_results")
    if gateway and membership is None:
        raise ValueError("gateway results require a game_id to split membership map")
    if membership is not None and not isinstance(membership, dict):
        raise ValueError("membership must map game_id to split")

    seen = set()
    groups = {}
    for row in rows:
        game = row.get("game_id") if isinstance(row, dict) else None
        if not isinstance(game, str) or not game.strip():
            raise ValueError("every result needs a nonempty game_id")
        if game in seen:
            raise ValueError(f"duplicate game_id {game}")
        seen.add(game)
        split = row.get("split") if membership is None else membership.get(game)
        if split not in ("public", "private") or row.get("split", split) != split:
            raise ValueError(f"{game} needs unambiguous public or private membership")
        try:
            groups.setdefault(split, {})[game] = _score(row, gateway)
        except ValueError as error:
            raise ValueError(f"{game}: {error}") from error

    if membership is not None and membership.keys() != seen:
        raise ValueError("missing results for declared members")
    for split, games in groups.items():
        if len(games) != SPLIT_SIZE:
            raise ValueError(f"{split} requires exactly {SPLIT_SIZE} games, received {len(games)}")
    return {split: {"score": fmean(games.values()), "games": games}
            for split, games in groups.items()}
