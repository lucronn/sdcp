"""Interpret organizer submission files without modifying the score or consulting the player."""

import argparse
import json
import math
from pathlib import Path


def by_game(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError('Expected a nonempty list of game rows')
    indexed = {}
    for row in rows:
        game = row.get('game_id') if isinstance(row, dict) else None
        if not isinstance(game, str) or not game.strip() or game in indexed:
            raise ValueError(f'Missing or duplicate game ID: {game!r}')
        indexed[game] = row
    return indexed


def unit_score(number):
    return type(number) in (int, float) and 0 <= number <= 1


def reading_status(result, score):
    raw = result.get('score')
    if raw is not None and type(raw) not in (int, float):
        raise ValueError(f'Invalid raw score for {result["game_id"]}')
    if 'score' in result:
        missing = raw is None or math.isnan(raw)
        clamped = 0.0 if missing else min(1.0, max(0.0, raw))
        if clamped != score:
            raise ValueError(f'Raw and file scores disagree for {result["game_id"]}')
    if result.get('status') is None:
        return 'unverified'
    if result['status'] != 'ok' or result.get('agent_error') or result.get('crashed_twice'):
        return 'incomplete'
    if 'score' not in result:
        return 'unverified'
    if missing:
        return 'unavailable'
    return 'measured' if math.isfinite(raw) else 'unverified'


def classify(rows, details=None):
    """Classify exact file rows against optional sibling gateway details."""
    files = by_game(rows)
    for game, row in files.items():
        if set(row) != {'game_id', 'score'} or not unit_score(row['score']):
            raise ValueError(f'Invalid submission row for {game}')
    if 'placeholder' in files:
        if len(files) != 1 or files['placeholder']['score'] != 0 or details is not None:
            raise ValueError('Placeholder conflicts with game evidence')
        return {'kind': 'save_placeholder', 'rows': rows}

    games = {}
    if details is not None:
        if not isinstance(details, dict):
            raise ValueError('Invalid gateway details')
        games = by_game(details.get('per_game_results'))
        if files.keys() != games.keys():
            raise ValueError(f'Submission and details name different games: '
                             f'file only {sorted(files.keys() - games)}, details only {sorted(games.keys() - files)}')
        if 'per_game_scores' in details:
            totals = details['per_game_scores']
            if not isinstance(totals, dict) or totals.keys() != files.keys() or any(
                not unit_score(value) or value != files[game]['score'] for game, value in totals.items()
            ):
                raise ValueError('Gateway summary and submission disagree')

    audited = []
    for game, row in files.items():
        reading = 'unverified'
        status = None
        if game in games:
            result = games[game]
            normalized = result.get('normalized_score')
            if not unit_score(normalized) or normalized != row['score']:
                raise ValueError(f'Normalized and file scores disagree for {game}')
            reading = reading_status(result, row['score'])
            status = result.get('status')
        audited.append(dict(row, reading=reading, episode_status=status))
    return {'kind': 'game_rows', 'rows': audited}


def scheduled_points(seconds):
    # The public SDK rounds game time to 20 fps. Decisions start at frame 4 and exclude the end.
    return max(0, (round(seconds * 20) - 1) // 4)


def episode_coverage(game_id, seconds, row, episode):
    """Compare a named file row with the registered game clock and native counters."""
    cadence = episode.get('cadence_stats')
    render = episode.get('render_stats')
    if any(value is not None and not isinstance(value, dict) for value in (cadence, render)):
        raise ValueError(f'Invalid cadence or rendering evidence for {game_id}')
    cadence, render = cadence or {}, render or {}
    replies = cadence.get('replies')
    scheduled = scheduled_points(seconds)
    elapsed = episode.get('elapsed_s')
    played = None
    if type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0 and render.get('game_s') == elapsed:
        played = scheduled_points(elapsed)
    valid_count = type(replies) is int and played is not None and 0 <= replies <= played
    steps = episode.get('steps')
    gap = steps - replies if valid_count and type(steps) is int and steps >= replies else None
    # At a wall cutoff the gateway can finish one prediction after the game's last input grid point.
    capped = render.get('wall_capped_s') is not None and render['wall_capped_s'] == elapsed
    consistent = gap == 0 or (gap == 1 and capped and steps <= played)
    errors = dict(action_errors=episode.get('action_errors'), refused=cadence.get('refused'),
                  dropped=episode.get('dropped'), cadence_dropped=cadence.get('dropped'))
    problems = []
    if not row:
        problems.append('missing score row')
    if not episode:
        problems.append('missing game details')
    if row and row.get('reading') not in ('measured', 'unavailable'):
        problems.append('unverified or incomplete score reading')
    if episode:
        if episode.get('status') != 'ok':
            problems.append('episode did not finish successfully')
        if episode.get('elapsed_s') != seconds or render.get('game_s') != seconds:
            problems.append('duration differs from registry')
        if 'wall_capped_s' not in render or render['wall_capped_s'] is not None or episode.get('wall_capped_s') is not None:
            problems.append('wall cap reached or unverified')
        if not valid_count or not replies or not consistent:
            problems.append('reply counts missing or inconsistent')
        if any(type(v) is not int or v != 0 for v in errors.values()):
            problems.append('control errors, drops or missing counters')
    evidence = dict(game_id=game_id, expected_s=seconds, elapsed_s=elapsed,
                rendered_s=render.get('game_s'), wall_capped_s=render.get('wall_capped_s'),
                status=episode.get('status'), scheduled=scheduled, played_grid_points=played,
                unplayed_grid_points=max(0, scheduled - played) if played is not None else None,
                steps=steps, replies=replies, steps_without_grid_receipt=gap,
                unanswered=played - replies if valid_count else None,
                file_score=row.get('score'), reading=row.get('reading'), **errors, problems=problems)
    if 'score' in episode:
        raw = episode['score']
        evidence['raw_score'] = raw if raw is None or math.isfinite(raw) else str(raw)
    return evidence


def roster_coverage(audit, details, registry):
    """Check membership against the registry even if both organizer outputs omit a game."""
    games = registry.get('games') if isinstance(registry, dict) else None
    if not isinstance(games, dict) or not games:
        raise ValueError('Expected a nonempty organizer game registry')
    if audit['kind'] != 'game_rows':
        raise ValueError('A save placeholder cannot demonstrate a game run')
    scores = by_game(audit['rows'])
    episodes = by_game(details['per_game_results']) if details is not None else {}
    coverage = []
    for name, spec in games.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(spec, dict):
            raise ValueError('Invalid organizer game record')
        minutes = spec.get('minutes', registry.get('default_minutes', 10))
        if type(minutes) not in (int, float) or not math.isfinite(minutes) or minutes <= 0:
            raise ValueError(f'Invalid duration for {name}')
        coverage.append(episode_coverage(name, minutes * 60, scores.get(name, {}), episodes.get(name, {})))
    unexpected = sorted(scores.keys() - games)
    return dict(kind='roster_coverage', complete=not unexpected and all(not g['problems'] for g in coverage),
                unexpected_games=unexpected, games=coverage)


def participant_health(path):
    """The stock inference server logs exceptions before replacing the reply with a legal skip."""
    loaded = errors = 0
    with Path(path).open(encoding='utf-8', errors='replace') as log:
        for line in log:
            loaded += line.startswith('[GGA InferenceServer] Loaded agent:')
            errors += line.rstrip() == '[GGA InferenceServer] Agent error:'
    return dict(loaded_agents=loaded, callback_errors=errors, clean=loaded == 1 and errors == 0)


def registry_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f'Duplicate organizer registry field: {key}')
        fields[key] = value
    return fields


def audit_file(parquet, *, registry=None, participant_log=None):
    import polars as pl

    parquet = Path(parquet)
    sibling = parquet.with_name('gga_run_details.json')
    details = None
    if sibling.exists():
        details = json.loads(sibling.read_text(encoding='utf-8'))
        if not isinstance(details, dict):
            raise ValueError('Expected an object in gga_run_details.json')
    audit = classify(pl.read_parquet(parquet).to_dicts(), details)
    if registry is None:
        if participant_log is not None:
            raise ValueError('A participant log requires a roster check')
        return audit
    registered = json.loads(Path(registry).read_bytes(), object_pairs_hook=registry_fields)
    report = roster_coverage(audit, details, registered)
    if participant_log is not None:
        report['participant'] = participant_health(participant_log)
        report['complete'] = report['complete'] and report['participant']['clean']
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parquet', type=Path)
    parser.add_argument('--registry', type=Path, help='Check every episode against this organizer games.json.')
    parser.add_argument('--participant-log', type=Path, help='Also check the stock inference server for fallback errors.')
    args = parser.parse_args()
    try:
        result = audit_file(args.parquet, registry=args.registry, participant_log=args.participant_log)
        print(json.dumps(result, indent=2, allow_nan=False))
        if result.get('complete') is False:
            parser.exit(1)
    except (ValueError, OSError) as error:
        parser.exit(1, f'{error}\n')
