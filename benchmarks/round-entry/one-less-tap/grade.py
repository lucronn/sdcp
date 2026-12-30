"""Recompute the effect of omitting one scheduled press from two verified camera ledgers."""
from argparse import ArgumentParser
from collections import Counter
from copy import copy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROLES = ("tap", "skip")
HORIZONS = (5, 10)
LABELS = (*ROLES, "tie", "unavailable")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def duration(move):
    tool, params = move
    if tool == "skip" and params == {}:
        return 0
    if tool == "press_key" and params.get("key") == "Space" and not set(params) - {"key", "hold_ms"}:
        ms = params.get("hold_ms", 100)
        if type(ms) is int and ms == 100:
            return ms
    raise ValueError(f"Unexpected physical command {move!r}")


def match(frame, tap_moves, skip_moves, tap_images, skip_images):
    require(frame in range(4, 1197, 8), "The intervention must replace a scheduled tap")
    require(len(tap_moves) == len(skip_moves) == 299, "Incomplete command stream")
    require(len(tap_images) == len(skip_images) == 1196, "Incomplete picture stream")
    for tick, (tap, skip) in enumerate(zip(tap_moves, skip_moves, strict=True), 1):
        requested = 4 * tick
        expected = 100 if requested % 8 == 4 else 0
        require(duration(tap) == expected, f"Timer changed at decision {requested}")
        require(duration(skip) == (0 if requested == frame else expected),
                f"Omission schedule changed at decision {requested}")
    delivery = frame + 4
    require(tap_images[:delivery] == skip_images[:delivery],
            f"Pictures differ before the omitted input at delivery frame {delivery}")
    return next((i for i, (a, b) in enumerate(zip(tap_images, skip_images, strict=True), 1) if a != b), None)


def measured(judge, folder, case, role, identity, expected):
    """Collect the pixel readings already made by the published referee during its full regrade."""
    readings = []

    def observe(image):
        score = judge.read_score(image)
        readings.append(score)
        return score

    referee = copy(judge)
    referee.read_score = observe
    card, images, moves = referee.measure(folder, case, role, identity)
    require(card == expected, f"The restored {case['game']}/{role} differs from its recorded grade")
    require((card['steps'], card['receipts'], card['pictures'], len(readings)) == (299, 298, 1196, 1196),
            "Incomplete minute or physical delivery ledger")
    return dict(card=card, images=images, moves=moves, readings=readings)


def witness(data, record):
    frame = record['frame']
    a = 0 if record['counter'] == 'score' else 1
    require(frame >= 2 and data['readings'][frame-2][a] == data['readings'][frame-1][a] == record['points'],
            f"Unconfirmed pictured score at frame {frame}")
    return dict(record, jpegs=data['images'][frame-2:frame])


def best_through(data, end):
    records = data['card']['scores']['60']['records']
    return witness(data, next(r for r in reversed(records) if r['frame'] <= end))


def window_current(data, delivery, end):
    # Both readings must be after delivery. No credit for a pair straddling the start or end.
    previous = best = None
    unread = 0
    for frame, (current, _) in enumerate(data['readings'][delivery:end], delivery + 1):
        unread += int(current is None)
        if current is not None and current == previous and (best is None or current > best['points']):
            best = dict(points=current, frame=frame, counter='score')
        previous = current
    return dict(peak=witness(data, best) if best is not None else None, unread_frames=unread)


def comparison(tap, skip):
    if tap is None or skip is None:
        return dict(label='unavailable', tap_minus_skip=None)
    difference = tap['points'] - skip['points']
    label = 'tap' if difference > 0 else 'skip' if difference < 0 else 'tie'
    return dict(label=label, tap_minus_skip=difference)


def outcomes(frame, tap, skip):
    first = match(frame, tap['moves'], skip['moves'], tap['images'], skip['images'])
    require(tap['card']['browser'] == skip['card']['browser'] and tap['card']['seed'] == skip['card']['seed'],
            "Game seed or browser differs between arms")
    delivery = frame + 4
    baseline = best_through(tap, delivery)
    require(best_through(skip, delivery) == baseline, "Pre-intervention confirmed scores differ")
    windows = {}
    for seconds in HORIZONS:
        end = delivery + 20 * seconds
        best, current = {}, {}
        for role, data in zip(ROLES, (tap, skip), strict=True):
            record = best_through(data, end)
            best[role] = dict(record, gain=record['points'] - baseline['points'])
            current[role] = window_current(data, delivery, end)
        best.update(comparison(best['tap'], best['skip']))
        current.update(comparison(current['tap']['peak'], current['skip']['peak']))
        windows[str(seconds)] = dict(last_frame=end, best=best, current=current)
    changed_jpegs = {r: d['images'][first-1] for r, d in zip(ROLES, (tap, skip), strict=True)} if first else None
    return dict(decision_frame=frame, delivery_frame=delivery, matched_pictures_through_delivery=delivery,
                history_jpegs=tap['images'][frame-4:frame], delivery_jpeg=tap['images'][delivery-1],
                first_different_picture=first, first_different_jpegs=changed_jpegs,
                baseline=baseline, horizons=windows)


def counts(labels):
    count = Counter(labels)
    require(set(count) <= set(LABELS), "Unknown outcome label")
    return {label: count[label] for label in LABELS}


def summarize(games, targets):
    decisions = [row for game in games.values() for row in game['decisions'].values()]
    per_horizon = {}
    for seconds in HORIZONS:
        rows = [row['horizons'][str(seconds)] for row in decisions]
        per_horizon[str(seconds)] = {key: counts(r[key]['label'] for r in rows) for key in ('best', 'current')}
    primary = per_horizon['10']['best']
    titles = [name for name, game in games.items() if any(game['primary'][key] for key in ROLES)]
    distinct = primary['tap'] + primary['skip']
    checks = dict(different=distinct >= targets['different'], games=len(titles) >= targets['games'],
                  both_actions=bool(primary['tap'] and primary['skip']))
    return dict(games=len(games), pairs=len(decisions), archived_timers=len(games), altered_minutes=len(decisions),
                invalid_altered_attempts=sum(r['invalid_attempts'] for r in decisions),
                horizons=per_horizon, primary_different=distinct, games_with_different_labels=titles,
                fixed_always_tap=dict(wins=primary['tap'], ties=primary['tie'], losses=primary['skip'],
                                      best_or_tied=primary['tap'] + primary['tie'], eligible=len(decisions)),
                targets=targets, checks=checks, passed=all(checks.values()))


def restore(reader, path, archive, roles, folder):
    require(archive['sha256'] == digest(path) and archive['bytes'] == path.stat().st_size
            and archive['roles'] == len(roles), f"Archive size, role count or hash differs for {path.name}")
    require(reader.restore(path, roles, folder) == archive['pictures'], "Archive picture count differs")


def grade_game(args, study, plan, judge, reader, identities, freeze_pin, name):
    case = study.case(args.benchmarks, name)
    panel = study.panel_name(args.benchmarks, name)
    registered = plan['games'][name]
    require(registered['panel'] == panel and registered['seed'] == case['seed'] and case['game'] == name,
            f"Wrong practice case {name}")
    origin = args.benchmarks / 'round-entry' / panel
    source = origin / 'games' / name
    saved = read(source / 'result.json')
    require(digest(source / 'result.json') == registered['result'] and saved['game'] == name and
            saved['registration'] == digest(origin / 'registration.json') and
            saved['archive']['sha256'] == registered['archive'] and
            saved['order'] == case['order'] and set(saved['players']) == set(case['order']),
            f"Altered reference card for {name}")
    decisions = {}
    with TemporaryDirectory() as temporary:
        scratch = Path(temporary)
        restore(reader, source / 'pictures.tar.xz', saved['archive'], case['order'], scratch / 'timer')
        timer = measured(judge, scratch / 'timer/periodic', case, 'periodic', identities['periodic'],
                         saved['players']['periodic'])
        for frame in study.FRAMES:
            folder = args.out / 'games' / name / str(frame)
            changed = read(folder / 'capture.json')
            require(changed['freeze'] == freeze_pin and changed['game'] == name and changed['frame'] == frame
                    and changed['role'] == 'omit' and changed['player'] == identities[frame]
                    and isinstance(changed['invalid'], list) and changed['attempt'] == len(changed['invalid']) + 1,
                    f"Wrong capture card for {name}/{frame}")
            for attempt, failure in enumerate(changed['invalid'], 1):
                require(failure['attempt'] == attempt and failure['role'] == 'omit' and failure['reason'],
                        f"Unaccounted invalid attempt in {name}/{frame}")
            local = scratch / str(frame)
            restore(reader, folder / 'pictures.tar.xz', changed['archive'], ['omit'], local)
            omitted = measured(judge, local / 'omit', case, 'omit', identities[frame], changed['card'])
            row = outcomes(frame, timer, omitted)
            decisions[str(frame)] = dict(row, invalid_attempts=len(changed['invalid']),
                                         capture=digest(folder / 'capture.json'), archive=changed['archive']['sha256'])
    primary = counts(r['horizons']['10']['best']['label'] for r in decisions.values())
    return dict(panel=panel, seed=case['seed'], reference_result=registered['result'],
                reference_archive=registered['archive'], decisions=decisions, primary=primary)


def grade(args):
    sys.path.insert(0, str(HERE))
    import study
    plan = read(args.freeze)
    require(plan == study.registration(args.benchmarks), "Freeze differs from the registered study")
    require(tuple(plan['horizons_seconds']) == HORIZONS and plan['targets'] == dict(different=6, games=4, both_actions=True),
            "Unrecognized horizon or label criteria")
    names = plan['names']
    require(len(names) == len(set(names)) == 12 and tuple(study.FRAMES) == (244, 604), "Incomplete study panel")
    folders = {p.parent for p in (args.out / 'games').glob('*/*/capture.json')}
    require(folders == {args.out / 'games' / n / str(f) for n in names for f in study.FRAMES},
            "Missing or unregistered captures")
    one_key = args.benchmarks / 'round-entry/one-key'
    sys.path.insert(0, str(one_key))
    from evidence import Recordings
    from regrade import Judge
    original = read(one_key / 'freeze.json')
    circuit = run_path(str(args.benchmarks / 'independent-circuit/circuit.py'))
    require(digest(args.source / 'practice_notebook.py') == original['practice']
            and circuit['sdk'](args.kit) == original['sdk'], "Practice harness or SDK differs from the timer")
    judge, reader = Judge(args.benchmarks, args.kit, args.cache), Recordings(args.benchmarks)
    identities = dict(periodic=original['players']['periodic'])
    with TemporaryDirectory() as temporary:
        for frame in study.FRAMES:
            path = Path(temporary) / f'{frame}.ipynb'
            path.write_bytes(study.book(frame))
            identities[frame] = judge.identity(path)
            require(identities[frame]['notebook'] == plan['books'][str(frame)], "Omission notebook changed")
    freeze_pin = digest(args.freeze)
    games = {}
    for name in names:
        games[name] = grade_game(args, study, plan, judge, reader, identities, freeze_pin, name)
        print(name, games[name]['primary'], flush=True)
    return dict(freeze=freeze_pin, games=games, summary=summarize(games, plan['targets']))


def self_test():
    """Exercise physical matching, the inclusive deadline and the two-frame confirmation boundary."""
    tap = ['press_key', {'key': 'Space'}]
    skip = ['skip', {}]
    timer = [tap if f % 8 == 4 else skip for f in range(4, 1197, 4)]
    omitted = list(timer)
    frame = 244
    omitted[frame // 4 - 1] = skip
    omitted[0] = ['press_key', {'key': 'Space', 'hold_ms': 100}]
    base = ['a'] * 1196
    other = base.copy()
    require(match(frame, timer, omitted, base, other) is None, 'Identical pictures did not tie')
    other[frame+4] = 'b'
    require(match(frame, timer, omitted, base, other) == frame + 5, 'Wrong first affected picture')
    for wrong_frame, early_image in ((frame, False), (frame+8, False), (frame, True)):
        actions, pictures = list(omitted), other.copy()
        if early_image:
            pictures[frame+3] = 'b'
        else:
            actions[wrong_frame // 4 - 1] = tap if wrong_frame == frame else skip
        try:
            match(frame, timer, actions, base, pictures)
        except ValueError:
            continue
        raise AssertionError('Accepted a broken branch command, prefix or suffix')
    readings = [(8, 12), (8, 12), (0, 12), (0, 12), (None, 12), (9, 12), (9, 12)]
    data = dict(images=list('abcdefg'), readings=readings)
    require(window_current(data, 1, 6)['peak'] == dict(points=0, frame=4, counter='score', jpegs=['c', 'd']),
            'Credited a confirmation across a window boundary')
    missing = window_current(data, 4, 6)
    require(missing == dict(peak=None, unread_frames=1), 'Unread or unconfirmed windows became zero')
    at_end = window_current(data, 4, 7)['peak']
    require(at_end['points'] == 9 and at_end['frame'] == 7 and comparison(at_end, at_end)['label'] == 'tie'
            and comparison(at_end, missing['peak'])['label'] == 'unavailable', 'Wrong cutoff or label')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for field in ('benchmarks', 'kit', 'source', 'cache', 'freeze', 'out'):
        parser.add_argument(field, type=lambda value: Path(value).resolve())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--record', action='store_true')
    mode.add_argument('--check', action='store_true', help='verify results.json (default)')
    options = parser.parse_args()
    if not __debug__:
        parser.error('Run with evidence assertions enabled')
    self_test()
    report = grade(options)
    output = options.out / 'results.json'
    if options.record:
        with output.open('x') as file:
            print(json.dumps(report, indent=2, allow_nan=False), file=file)
    else:
        require(read(output) == report, 'Reconstructed outcomes differ from results.json')
    print(json.dumps(report['summary'], indent=2))
