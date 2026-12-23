"""Run full Linux course pairs and camera-matched single-response diagnostics."""
import argparse
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
RESERVE = HERE.parent / 'return-reserve'
sys.path.insert(0, str(HERE.parent / 'last-clear-turn'))
from study import build
from pair import capture, game, read, role_report, save, stage
from probe import build_case

COURSES = {'s': (410563, 120, 'trial'), 't': (107043, 120, 'release'),
           'stock': (None, 30, 'trial'), 'y': (988627, 120, 'release')}
PROBES = ('control', 'key372', 'key376', 'key380')
REPEATS = {'repeat372': 'key372', 'repeat380': 'key380'}


def substitution(case):
    if case == 'control':
        return ''
    choice = read(HERE / 'choices.json')[case.removeprefix('key')]
    return f"""
# External single-response diagnostic on the registered participant picture.
from hashlib import sha256 as _diagnostic_hash
_normal_racing_step = Agent.step

def _replace_one_reply(self, obs, tools):
    normal = _normal_racing_step(self, obs, tools)
    if obs.frame == {choice['frame']} and _diagnostic_hash(obs.image).hexdigest() == {choice['image']!r}:
        from gga.protocol import Action
        assert [normal.tool, normal.params] == {choice['original']!r}
        return Action(*{choice['cleaned']!r})
    return normal

Agent.step = _replace_one_reply
"""


def diagnostic(root, case):
    base = root / 'base'
    stage(base, notebook_release=read(HERE / 'release.json'))
    for patch in (RESERVE / 'planner.patch', RESERVE / 'committed-return/other.patch'):
        subprocess.run(['patch', '-p1', '-i', patch], cwd=base / 'source', check=True)
    out = root / 'evidence'
    identity = build_case(base, out, case, substitution)
    assert identity == read(HERE / 'diagnostics.json')[case]
    save(out / 'builds.json', {'player': identity})
    save(out / 'host.json', dict(os=platform.system(), machine=platform.machine(),
                                 stage=read(base / 'stage.json'), case=case))
    subprocess.run([sys.executable, __file__, out, 's', '--play', 'player'], check=True)
    subprocess.run([sys.executable, __file__, out, 's', '--audit', 'player'], check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('name', choices=(*COURSES, *PROBES))
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--play', choices=('release', 'trial', 'player'))
    mode.add_argument('--audit', choices=('release', 'trial', 'player'))
    a = p.parse_args()
    root = a.root.resolve()
    if a.play:
        seed, seconds, _ = COURSES[a.name]
        game(root, a.name, a.play, minutes=seconds / 60, seed=seed)
    elif a.audit:
        role_report(root, a.name, a.audit, audit=True, study=root if a.audit == 'player' else HERE, courses=COURSES)
    elif a.name in PROBES:
        diagnostic(root, a.name)
    else:
        capture(root / 'evidence', a.name, study=HERE, courses=COURSES, runner=__file__, audit=True, builder=build)
