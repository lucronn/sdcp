"""Verify the registered racing comparison from the original notebook and organizer files."""
import argparse
from contextlib import chdir, redirect_stdout
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from ablation import separate
from check_cap import check as check_cap
from overlay_test import challenge
from pack import NAMES
from race_score import read_race_score, read_racing_line, summarize_races, summarize_racing_line
from replay import compare, load_agent

HERE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def notebook(folder, name, expected):
    package = HERE / (name + '.ipynb')
    assert sha256(package.read_bytes()).hexdigest() == expected
    folder.mkdir()
    cells = load(package)['cells']
    for cell in cells:
        first, _, content = ''.join(cell['source']).partition('\n')
        if first.startswith('%%writefile '):
            filename = first.split()[1]
            assert Path(filename).name == filename and filename.endswith('.py')
            (folder / filename).write_text(content)
    return next(''.join(cell['source']) for cell in cells if cell['id'] == 'native-helpers')


def check_game(folder, agent, picture, expected_hash, seconds, *, day='2026-11-03', expected_salt=None, expected_missing=()):
    import polars as pl
    practice = load(folder / 'practice.json')
    details = load(folder / 'gga_run_details.json')
    assert practice['practice_date'] == day
    if expected_salt is not None:
        assert practice['practice_seed_salt'] == expected_salt
    elif folder.name != 'diagnostic-course':
        assert practice['practice_seed_salt'] == ('sdcp-visible-cap-a' if folder.name.startswith('mac-') else 'sdcp-visible-cap-b')
    row, = details['per_game_results']
    submission, = pl.read_parquet(folder / 'submission.parquet').to_dicts()
    turns, packets = lines(folder / 'turns.jsonl'), lines(folder / 'packets.jsonl')
    assert practice['notebook_sha256'] == expected_hash and row['seed'] == practice['seed']
    assert row['status'] == 'ok' and practice['raw_score'] == row['score']
    assert submission == practice['gateway_row']
    assert row['game_id'] == submission['game_id'] == 'off_line'
    assert submission['score'] == details['per_game_scores']['off_line']
    assert row['elapsed_s'] == seconds == practice['game_s']
    expected_frames = list(range(4, seconds * 20, 4))
    missing = set(expected_missing)
    assert missing <= set(expected_frames)
    delivered = [f for f in expected_frames if f not in missing]
    assert [p['frame'] for p in packets] == [t['frame'] for t in turns] == delivered
    assert len(turns) == row['steps'] == practice['steps'] == row['cadence_stats']['replies']
    grid = practice['decision_grid']
    assert grid['unobserved_points'] == len(missing)
    assert grid['gaps'] == sum(f-4 not in missing for f in missing)
    assert row['action_errors'] == row['dropped'] == row['cadence_stats']['refused'] == 0
    assert practice['dropped'] == practice['agent_errors'] == practice['refused'] == 0
    for t, p in zip(turns, packets, strict=True):
        assert t['image_sha256'] == p['image'] == p['frames'][-1][1]
        assert p['last_action'] == t['previous']
        assert t['previous'].get('ok', True)
        assert all(picture(h) for _, h in p['frames'])
        board = agent.track_image(picture(p['image']))
        screen, score = read_race_score(board)
        line = read_racing_line(board) if screen == 'racing' else None
        assert (screen, score) == (t['race_screen'], t['race_score']), t['frame']
        if 'race_line' in t:
            assert line == t['race_line']
        t['race_line'] = line
    race = summarize_races((t['frame'], t['race_screen'], t['race_score']) for t in turns)
    stripe = summarize_racing_line(turns)
    assert race == practice['racing']
    if 'racing_line' in practice:
        assert stripe == practice['racing_line']
    if 'racing_peak_picture' in practice:
        peak = practice['racing_peak_picture']
        photo = folder / 'race-peak.jpg'
        assert sha256(photo.read_bytes()).hexdigest() == peak['sha256']
    else:
        peak = load(folder / 'last-hud.json')
        peak['sha256'] = sha256((folder / 'last-hud.jpg').read_bytes()).hexdigest()
    assert race['best_visible'] == peak['score']
    assert any(t['frame'] == peak['frame'] and t['image_sha256'] == peak['sha256'] and
               t['race_score'] == peak['score'] for t in turns)
    summary = dict(seed=practice['seed'], displayed_peak=peak['score'], peak_frame=peak['frame'],
                   raw_score=row['score'], gateway_score=submission['score'], decisions=len(turns),
                   finishes=len(race['completed_scores']), off_stripe=stripe['purple'],
                   missed=len(missing), dropped=0, refused=0, errors=0)
    return summary, turns, packets, practice['racing_opening']


def pair(host, games):
    a, b = (games[host+'-'+name] for name in ('installed','candidate'))
    assert a[0]['seed'] == b[0]['seed']
    assert a[3]['layout_sha256'] == b[3]['layout_sha256']
    assert a[3]['menu'] == b[3]['menu'] and a[3]['start'] == b[3]['start']
    first = None
    for left, right, lp, rp in zip(a[1], b[1], a[2], b[2], strict=True):
        if (left['tool'], left['params']) != (right['tool'], right['params']):
            first = dict(frame=left['frame'], matching_picture=left['image_sha256']==right['image_sha256'],
                         matching_pending_program=lp['program']==rp['program'], installed=[left['tool'],left['params']],
                         candidate=[right['tool'],right['params']])
            break
    score_differences = [
        (left['frame'], right['race_score'] - left['race_score'])
        for left, right in zip(a[1], b[1], strict=True)
        if left['race_screen'] == right['race_screen'] == 'racing'
        and left['race_score'] is not None and right['race_score'] is not None
    ]
    return dict(seed=a[0]['seed'], opening_layout=a[3]['layout_sha256'],
                difference=b[0]['displayed_peak']-a[0]['displayed_peak'], first_different_request=first,
                different_requests=sum((l['tool'], l['params']) != (r['tool'], r['params'])
                                       for l, r in zip(a[1], b[1], strict=True)),
                same_pictures=sum(l['image_sha256'] == r['image_sha256']
                                  for l, r in zip(a[1], b[1], strict=True)),
                first_score_difference=next((v for v in score_differences if v[1]), None),
                largest_sampled_lead=max(v for _, v in score_differences),
                largest_sampled_deficit=min(v for _, v in score_differences),
                extra_finishes=b[0]['finishes']-a[0]['finishes'])


def verify(extracted, work, sdk):
    builds = load(HERE/'builds.json')
    native = notebook(work/'installed', 'installed', builds['installed.ipynb'])
    assert notebook(work/'candidate', 'candidate', builds['candidate.ipynb']) == native
    for p in (work/'installed').glob('*.py'):
        if p.name != 'agent.py':
            assert p.read_bytes() == (work/'candidate'/p.name).read_bytes()
    patch = ''.join(unified_diff((work/'installed/agent.py').read_text().splitlines(True),
                                 (work/'candidate/agent.py').read_text().splitlines(True),
                                 fromfile='a/agent.py', tofile='b/agent.py')).encode()
    assert patch == (HERE/'candidate.patch').read_bytes()
    assert sha256(patch).hexdigest() == builds['candidate.patch']
    if sdk:
        sys.path.insert(0, str(sdk))
    with chdir(work/'installed'), redirect_stdout(sys.stderr):
        exec(native, {})
    sys.path.insert(0, str(work/'installed'))
    original = load_agent(work/'installed/agent.py', 'original_racer')
    trial = load_agent(work/'candidate/agent.py', 'trial_racer')
    pixels = {}
    def picture(digest):
        if digest not in pixels:
            data = (extracted/'pictures'/(digest+'.jpg')).read_bytes()
            assert sha256(data).hexdigest() == digest
            pixels[digest] = data
        return pixels[digest]
    games = {}
    for name in NAMES:
        variant = 'candidate' if name.endswith('candidate') else 'installed'
        games[name] = check_game(extracted/name, original, picture, builds[variant+'.ipynb'], 75)
    diagnostic = games['diagnostic-course']
    photos = {r['frame']:r['image_sha256'] for r in diagnostic[1]}
    check_cap(trial, lambda f: picture(photos[f]))
    if sdk:
        report = compare(extracted/'diagnostic-course', original, trial)
        assert json.loads(json.dumps(report)) == load(HERE/'replay.json')
        parts = separate(extracted/'diagnostic-course', original, trial)
        assert json.loads(json.dumps(parts)) == load(HERE/'ablation.json')
    pairs = {host:pair(host,games) for host in ('mac','linux')}
    assert len({p['seed'] for p in pairs.values()}) == len(pairs)
    short_pass = (min(p['difference'] for p in pairs.values()) >= 0
                  and sum(p['difference'] for p in pairs.values()) >= 5
                  and max(p['extra_finishes'] for p in pairs.values()) <= 0)
    selection = load(HERE/'selection.json')
    assert selection['ten_minute_qualification'] == short_pass
    if not short_pass:
        assert selection['selected'] == 'installed'
        assert selection['selected_notebook_sha256'] == dict.fromkeys(('mac','linux'), builds['installed.ipynb'])
    return dict(games={n:g[0] for n,g in games.items()}, pairs=pairs, short_qualification=short_pass,
                overlay_experiment=challenge(trial, games, picture))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, help='Path to the official kit containing gga/protocol.py for decision replay')
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        work = Path(directory)
        evidence = work/'evidence'
        evidence.mkdir()
        with tarfile.open(HERE/'races.tar.xz') as archive:
            archive.extractall(evidence, filter='data')
        print(json.dumps(verify(evidence, work, args.sdk.resolve() if args.sdk else None), indent=2))
