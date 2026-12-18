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
            raise ValueError('Submission and details name different games')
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


def audit_file(parquet):
    import polars as pl

    parquet = Path(parquet)
    sibling = parquet.with_name('gga_run_details.json')
    details = None
    if sibling.exists():
        details = json.loads(sibling.read_text(encoding='utf-8'))
        if not isinstance(details, dict):
            raise ValueError('Expected an object in gga_run_details.json')
    return classify(pl.read_parquet(parquet).to_dicts(), details)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parquet', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit_file(args.parquet), indent=2, allow_nan=False))
    except (ValueError, OSError) as error:
        parser.exit(1, f'{error}\n')
