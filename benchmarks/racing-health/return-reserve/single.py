"""Replace exactly one earlier response in the released racer on its registered camera."""
import argparse
from pathlib import Path
import shutil
import sys

from races import HERE
from probe import build_case, pins
from pair import game, read, save, stage


def selected():
    row=read(HERE/'archived.json')['s']
    result={}
    if row['first']:
        result['first']=row['first']
    last=row['last_before_departure']
    if last and (not result or last['frame']!=result['first']['frame']):
        result['departure']=last
    return result


def intervention(case):
    row=selected()[case]
    return f"""
# One camera-matched substitution for the external practice study.
from hashlib import sha256 as _picture_digest
_released_step = Agent.step

def _earlier_turn(self, obs, tools):
    original = _released_step(self, obs, tools)
    if obs.frame == {row['frame']} and _picture_digest(obs.image).hexdigest() == {row['image']!r}:
        from gga.protocol import Action
        assert [original.tool,original.params] == {row['release']!r}
        return Action({row['trial'][0]!r}, {row['trial'][1]!r})
    return original

Agent.step = _earlier_turn
"""


def capture(root, case):
    base=root/'base'
    stage(base,notebook_release=pins())
    folder=root/'entrant'
    identity=build_case(base,folder,case,intervention)
    game(folder,'s','player',minutes=2,seed=410563)
    assert read(folder/'s-player/practice.json')['notebook_sha256']==identity['notebook']
    folder.rename(root/'evidence')
    out=root/'evidence'
    save(out/'identity.json',identity)
    shutil.copyfile(base/'stage.json',out/'stage.json')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('case',choices=selected())
    a=p.parse_args();capture(a.root.resolve(),a.case)
