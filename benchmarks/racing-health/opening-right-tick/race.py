"""Run one registered opening steering comparison against the selected notebook on Linux."""
import argparse
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH / 'last-clear-turn'))
from probe import build_case
from pair import game, read, role_report, save, stage

ROAD = 'open6'
COURSES = {ROAD: (669952, 120, 'player')}


def pins():
    return {**read(HEALTH / 'next-program-clearance/package.json'), 'release': 'next-contact-racer'}


def substitution(case):
    if case == 'control':
        return ''
    target = read(HERE / 'choice.json')
    keys = target['alternatives'][case]
    return f"""
# Single-reply intervention for a registered practice recording only.
from hashlib import sha256 as _picture_digest
_selected_step = Agent.step

def _opening_probe(self, obs, tools):
    reply = _selected_step(self, obs, tools)
    if obs.frame == {target['frame']} and _picture_digest(obs.image).hexdigest() == {target['image']!r}:
        from gga.protocol import Action
        assert [reply.tool, reply.params] == {target['action']!r}
        return Action('sequence', {{'steps': race_key_steps({keys!r})}})
    return reply

Agent.step = _opening_probe
"""


def build_all(root):
    base = root / 'base'
    stage(base, notebook_release=pins())
    builds = {case: build_case(base, root / ('pin-' + case), case, substitution)
              for case in ('control', *read(HERE / 'choice.json')['alternatives'])}
    assert builds['control'] == read(HEALTH / 'next-program-clearance/builds.json')['trial']
    return builds


def run(root, case):
    base = root / 'base'
    stage(base, notebook_release=pins())
    out = root / 'evidence'
    identity = build_case(base, out, case, substitution)
    assert identity == read(HERE / 'builds.json')[case]
    save(out / 'builds.json', {'player': identity})
    save(out / 'host.json', dict(os=platform.system(), machine=platform.machine(), case=case,
                                 stage=read(base / 'stage.json')))
    for mode in ('--play', '--audit'):
        subprocess.run([sys.executable, __file__, out, case, mode], check=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('case', choices=('control', *read(HERE / 'choice.json')['alternatives']))
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--play', action='store_true')
    mode.add_argument('--audit', action='store_true')
    args = cli.parse_args()
    root = args.root.resolve()
    if args.play:
        game(root, ROAD, 'player', minutes=2, seed=COURSES[ROAD][0])
    elif args.audit:
        role_report(root, ROAD, 'player', audit=True, study=root, courses=COURSES)
    else:
        run(root, args.case)
