"""Compare visible practice scores using the downloaded organizer's normalization."""
import math

from practice_scores import measure, practice_score


METRICS = {'off_line': 'score', 'blarglike': 'score', 'cavebots': 'survival_seconds',
           'asteroid_capitalist': 'dollars'}


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def cash_readings(receipt, total):
    legs = (receipt.get('flight_earnings') or {}).get('legs') or []
    balances = []
    for leg in legs:
        if leg.get('reliable') is True:
            amount = leg.get('result_cash')
            balance = measure(leg.get('confirmed_peak') if amount is None else amount)
            if balance is not None:
                balances.append(balance)
    partial = len(balances) < len(legs)
    if legs and (partial or sum(balances) != total):
        total = None
    return {'highest_single_balance': (max(balances, default=None), 'corroborated_flight_legs', partial),
            'sum_across_lives': (total, 'reconciled_earnings_across_lives', False)}


def comparable_episode(receipt):
    minutes, seconds = receipt.get('minutes'), receipt.get('game_s')
    grid = receipt.get('decision_grid') or {}
    last, frame, cadence = receipt.get('last_observation_s'), grid.get('last_frame'), grid.get('grid_frames')
    return (finite(minutes) and minutes > 0 and finite(seconds) and seconds > 0
            and abs(seconds - 60 * minutes) <= .25 and receipt.get('wall_capped_s') is None
            and all(receipt.get(key) == 0 for key in ('agent_errors', 'refused', 'dropped'))
            and type(frame) is int and frame > 0 and type(cadence) is int and cadence > 0
            and grid.get('first_frame') == cadence and finite(last) and last > 0
            and 0 <= seconds - last <= cadence * last / frame + 1e-6
            and type(receipt.get('steps')) is int and receipt['steps'] > 0
            and grid.get('observed_points') == receipt['steps'] and grid.get('unobserved_points') == 0)


def game_reference(receipt, registry, sdk):
    observed = practice_score(receipt)
    game, value = observed['game'], observed['value']
    rule = (registry.get(game) or {}).get('scoring') or {}
    config = {k: rule[k] for k in ('metric', 'direction', 'reference', 'floor', 'idle') if k in rule}
    if game == 'asteroid_capitalist':
        readings = cash_readings(receipt, value)
    else:
        if game == 'cavebots' and value is not None:
            value = math.floor(value)
        readings = {'observed': (value, observed['evidence'], observed['lower_bound'])}

    reason = None
    if game not in METRICS or rule.get('metric') != METRICS[game] or rule.get('direction') != 'maximize':
        reason = 'missing_or_incompatible_rule'
    elif (not finite(rule.get('reference')) or
          any(v is not None and not finite(v) for v in (rule.get('floor'), rule.get('idle')))):
        reason = 'invalid_reference'
    else:
        floor = sdk.floor_of(rule)
        if rule['reference'] <= (floor or 0):
            reason = 'invalid_reference'

    comparisons = {}
    for name, (reading, evidence, minimum) in readings.items():
        unavailable = reason or ('missing_observation' if reading is None else None)
        ratio = None if unavailable else sdk.normalize(reading, rule['reference'], rule['direction'], floor)
        comparisons[name] = dict(value=reading, normalized=ratio, evidence=evidence if reading is not None else None,
                                 lower_bound=bool(minimum and reading is not None), unavailable=unavailable)
    return dict(game=game, unit=observed['unit'], minutes=receipt.get('minutes'), game_s=receipt.get('game_s'),
                complete=comparable_episode(receipt), rule=config, raw_score=receipt.get('raw_score'),
                gateway_row=receipt.get('gateway_row'), comparisons=comparisons)


def circuit_reference(rows, sdk):
    by_game = {row['game']: row for row in rows}
    complete = (len(rows) == len(METRICS) and by_game.keys() == METRICS.keys()
                and all(row['complete'] for row in rows) and len({row['minutes'] for row in rows}) == 1)
    means = {}
    for scenario in ('highest_single_balance', 'sum_across_lives'):
        mean, minimum = None, False
        reason = 'incomplete_or_unequal_circuit'
        if complete:
            readings = {game: row['comparisons'][scenario if game == 'asteroid_capitalist' else 'observed']
                        for game, row in by_game.items()}
            if all(r['normalized'] is not None for r in readings.values()):
                mean = sdk.aggregate({game: r['normalized'] for game, r in readings.items()})
                minimum = any(r['lower_bound'] for r in readings.values())
                reason = None
            else:
                reason = 'missing_comparison'
        means[scenario] = dict(mean=mean, lower_bound=minimum, unavailable=reason)
    return means


def saved_report(receipt, registry, sdk):
    if 'episodes' not in receipt:
        return game_reference(receipt, registry, sdk)
    rows = [game_reference(episode, registry, sdk) for episode in receipt['episodes']]
    return dict(games=rows, means=circuit_reference(rows, sdk))
