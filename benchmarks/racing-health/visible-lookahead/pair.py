"""Play each frozen racer once, then reconstruct its controls from the saved camera."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

STUDY = Path(__file__).resolve().parent
BENCH = STUDY.parents[1]
sys.path[:0] = [str(BENCH/'submission-output/public-roster/hosted-linux'), str(STUDY.parent/'steering-timeline')]
from prepare import stage
from run import game
from observe import inspect

COURSES = {
    'f': (223607, 120, 'trial'), 'g': (244949, 45, 'release'),
    'e': (173205, 120, 'release'), 'a': (314159, 30, 'trial'),
    'stock': (None, 30, 'release'), 'k': (360555, 120, 'trial'), 'l': (412311, 120, 'release'),
}


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def camera_opening(race, practice):
    original = practice.get('racing_opening')
    if original is not None:
        return original

    from practice_notebook import _racing_window

    turns = [json.loads(line) for line in (race/'turns.jsonl').read_bytes().splitlines()]
    # Keep the original 16-frame stride, clock, scoreboard and obstacle checks.
    # The retained opening ends at frame 240. Stop at the first qualifying sample.
    for last in range(124, 241, 16):
        opening = _racing_window(race, turns, tuple(range(12, last + 1, 16)))
        if opening is not None:
            return opening
    raise ValueError(f'No distinguishable racing layout in the retained opening of {race.name}')


def role_report(root, road, role, *, audit=False, study=STUDY, courses=COURSES):
    sys.path[:0] = [str(root/role), str(root/'kit')]
    race = root/(road+'-'+role)
    replay = inspect(race, role, builds=read(study/'builds.json'), include_crashes=True)
    practice = read(race/'practice.json')
    cards = practice['racing']
    assert replay['matched'] == replay['turns']
    if not audit:
        assert replay['complete']
    assert len(replay['native_crashes']) == len(cards['completed_scores'])
    assert replay['course'] == (courses[road][0] or 'stock')
    assert replay['raw'] is None and replay['saved'] == 0.
    row = dict(
        road=road, role=role, seconds=practice['game_s'], turns=replay['turns'],
        matched=replay['matched'], camera_frames=replay['native_frames'], drawn=replay['drawn'],
        crashes=len(replay['native_crashes']), crash_frames=[r['frame'] for r in replay['native_crashes']],
        final=cards['ongoing_score'], hud_best=cards['best_visible'], printed_scores=cards['completed_scores'],
        life_hud_peaks=cards['completed_hud_peaks'], raw=replay['raw'], saved=replay['saved'],
        book=practice['notebook_sha256'], layout=camera_opening(race, practice)['layout_sha256'])
    if audit:
        row['complete'] = replay['complete']
        row['decision_grid'] = practice['decision_grid']
    save(root/(role+('-audit.json' if audit else '-result.json')), row)


def check_player(root, role, identity):
    book = root/(role+'.ipynb')
    assert sha256(book.read_bytes()).hexdigest() == identity['notebook']
    assert sha256((root/role/'agent.py').read_bytes()).hexdigest() == identity['agent']
    cell, = [c for c in read(book)['cells'] if c['id']=='native-helpers']
    subprocess.run([sys.executable,'-c',''.join(cell['source'])+'\nassert all(results.values())'],
                   cwd=root/role, check=True)


def build(root, study=STUDY):
    frozen = read(BENCH/'maze-control-clock/frame-pacing/draw-stages/inputs.json')
    stage(root, notebook_release=frozen)
    source = root/'source'
    source.rename(root/'release')
    (root/'sdcp-contest.ipynb').rename(root/'release.ipynb')
    trial = root/'trial'
    shutil.copytree(root/'release', trial)
    subprocess.run(['patch','-p1','-i',study/'planner.patch'], cwd=trial, check=True)
    subprocess.run([sys.executable,'build_submission.py',root/'trial.ipynb'], cwd=trial, check=True)
    builds = read(study/'builds.json')
    for role in ('release','trial'):
        check_player(root, role, builds[role])


def capture(root, road, *, study=STUDY, courses=COURSES, runner=__file__, audit=False, builder=build, order=None):
    builder(root, study)
    if order is None:
        first = courses[road][2]
        order = [first, 'release' if first == 'trial' else 'trial']
    for role in order:
        with (root/(road+'-'+role+'.log')).open('x') as log:
            subprocess.run([sys.executable,runner,root,road,'--play',role], stdout=log,
                           stderr=subprocess.STDOUT, check=True)
    for role in order:
        subprocess.run([sys.executable,runner,root,road,'--audit' if audit else '--verify',role], check=True)
    seen = {}
    for role in order:
        for picture in (root/(road+'-'+role)/'pictures').glob('*.jpg'):
            prior = seen.setdefault(picture.name, picture)
            if prior != picture and prior.read_bytes() == picture.read_bytes():
                tmp = picture.with_suffix('.link')
                os.link(prior, tmp)
                tmp.replace(picture)
    kit_hashes = read(BENCH/'submission-output/public-roster/hosted-linux/inputs.json')['files']
    assert all(sha256((root/'kit'/n).read_bytes()).hexdigest()==v for n,v in kit_hashes.items())
    save(root/'host.json',dict(os=platform.system(), machine=platform.machine(), order=order,
         stage=read(root/'stage.json'), run=os.environ.get('GITHUB_RUN_ID')))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('road',choices=COURSES)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--play',choices=('release','trial'))
    mode.add_argument('--verify',choices=('release','trial'))
    mode.add_argument('--audit',choices=('release','trial'),help='Retain the observed completeness and all actual controls.')
    a = cli.parse_args()
    root = a.root.resolve()
    if a.play:
        seed, seconds, _ = COURSES[a.road]
        game(root,a.road,a.play,minutes=seconds/60,seed=seed)
    elif a.verify or a.audit:
        role_report(root,a.road,a.verify or a.audit,audit=a.audit is not None)
    else:
        capture(root,a.road)
