"""Build a camera-matched one-reply diagnostic and play a complete public practice race."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from trace import HERE, HEALTH, read
from choices import KEYS, NAMES
sys.path.insert(0,str(HEALTH/'last-clear-turn'))
from probe import build_case
from pair import game, role_report, save, stage

COURSE = {'z3':(473280,120,'player')}


def pins():
    package = read(HEALTH/'road-debris/low-health/package.json')
    return {**package,'release':'low-health-racer'}


def substitution(case):
    if case == 'control':
        return ''
    row = read(HERE/'choices.json')['targets'][case]
    keys = [KEYS[m] for m in row['full_price']]
    return f"""
# Diagnostic for one registered response. Never entered in the competition.
from hashlib import sha256 as _picture_sha256
_selected_step = Agent.step

def _one_changed_reply(self, obs, tools):
    original = _selected_step(self, obs, tools)
    if obs.frame == {row['frame']} and _picture_sha256(obs.image).hexdigest() == {row['image']!r}:
        from gga.protocol import Action
        assert [original.tool,original.params] == {row['action']!r}
        return Action('sequence', {{'steps': race_key_steps({keys!r})}})
    return original

Agent.step = _one_changed_reply
"""


def run(root,case):
    base = root/'base'
    stage(base,notebook_release=pins())
    out = root/'evidence'
    identity = build_case(base,out,case,substitution)
    assert identity == read(HERE/'builds.json')[case]
    save(out/'builds.json',{'player':identity})
    save(out/'host.json',dict(os=platform.system(),machine=platform.machine(),case=case,stage=read(base/'stage.json')))
    for mode in ('--play','--audit'):
        subprocess.run([sys.executable,__file__,out,case,mode],check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('case',choices=('control',*NAMES))
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--play',action='store_true')
    mode.add_argument('--audit',action='store_true')
    a=p.parse_args()
    root=a.root.resolve()
    if a.play:
        game(root,'z3','player',minutes=2,seed=COURSE['z3'][0])
    elif a.audit:
        role_report(root,'z3','player',audit=True,study=root,courses=COURSE)
    else:
        run(root,a.case)
