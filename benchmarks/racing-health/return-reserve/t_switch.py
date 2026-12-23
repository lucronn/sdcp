"""Cross the first changed road T reply with the later driving policy."""
import argparse
from pathlib import Path
import shutil

from races import HERE, COURSES, build
from pair import game, read, save
from probe import build_case

CASES={'first-only':('release','trial'), 'after-first':('trial','release')}


def correction(case):
    parent,other=CASES[case]
    row=read(HERE/'archived.json')['t']['first']
    return f"""
# External single-command practice intervention.
from hashlib import sha256 as _picture_digest
_normal_step = Agent.step

def _one_t_reply(self, obs, tools):
    original = _normal_step(self, obs, tools)
    if obs.frame == {row['frame']} and _picture_digest(obs.image).hexdigest() == {row['image']!r}:
        from gga.protocol import Action
        assert [original.tool,original.params] == {row[parent]!r}
        return Action({row[other][0]!r}, {row[other][1]!r})
    return original

Agent.step = _one_t_reply
"""


def entrant(root,players,case):
    stage=root/'stage'
    stage.mkdir(parents=True)
    (stage/'source').symlink_to(players/CASES[case][0],target_is_directory=True)
    (stage/'kit').symlink_to(players/'kit',target_is_directory=True)
    return build_case(stage,root/'entrant',case,correction)


def capture(root,case):
    players=root/'players'
    build(players,HERE)
    identity=entrant(root,players,case)
    game(root/'entrant','t','player',minutes=2,seed=COURSES['t'][0])
    race=root/'entrant/t-player'
    assert read(race/'practice.json')['notebook_sha256']==identity['notebook']
    out=root/'evidence';out.mkdir()
    race.rename(out/'t-player')
    save(out/'identity.json',identity)
    shutil.copyfile(players/'stage.json',out/'stage.json')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('case',choices=CASES)
    a=p.parse_args();capture(a.root.resolve(),a.case)
