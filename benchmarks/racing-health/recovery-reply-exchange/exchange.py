"""Run the two parent racers with their ordinary or exchanged first reply."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

SCRIPTS = Path(__file__).resolve().parent
HEALTH = SCRIPTS.parent
HERE = HEALTH / os.environ.get('SDCP_RACING_EXCHANGE', SCRIPTS.name)
sys.path.insert(0, str(HEALTH / 'last-clear-turn'))
from study import build as build_parents
from pair import capture, check_player, game, read, role_report, save

SUITE = read(HERE / 'suite.json')
PARENTS = HEALTH / SUITE['parents']
ROADS = SUITE['roads']
ROLES = ('release', 'trial')
CASES = {road+'-'+mode: (seed, 120, ROLES[(i+j)%2])
         for i,(road,(_,seed)) in enumerate(ROADS.items()) for j,mode in enumerate(('control','exchange'))}


def replacement(road, role):
    target = read(HERE / 'choices.json')[road]
    other = 'release' if role == 'trial' else 'trial'
    return f"""
# One registered reply in a diagnostic practice notebook.
from hashlib import sha256 as _diagnostic_picture
_parent_step = Agent.step

def _exchange_reply(self, obs, tools):
    answer = _parent_step(self, obs, tools)
    if obs.frame == {target['frame']} and _diagnostic_picture(obs.image).hexdigest() == {target['picture']!r}:
        assert [answer.tool, answer.params] == {target[role]['action']!r}
        from gga.protocol import Action
        return Action(*{target[other]['action']!r})
    return answer

Agent.step = _exchange_reply
"""


def prepare_case(root, case):
    road, mode = case.split('-')
    parents = read(PARENTS / 'builds.json')
    identities = {}
    for role in ROLES:
        agent = root / role / 'agent.py'
        book = root / (role + '.ipynb')
        assert sha256(agent.read_bytes()).hexdigest() == parents[role]['agent']
        assert sha256(book.read_bytes()).hexdigest() == parents[role]['notebook']
        if mode == 'exchange':
            with agent.open('a') as out:
                out.write(replacement(road, role))
            subprocess.run([sys.executable,'build_submission.py',book],cwd=agent.parent,check=True)
        ident = dict(agent=sha256(agent.read_bytes()).hexdigest(), notebook=sha256(book.read_bytes()).hexdigest())
        check_player(root, role, ident)
        identities[role] = ident
    save(root / 'builds.json', identities)
    return identities


def stage_case(root, case):
    build_parents(root, PARENTS)
    assert prepare_case(root, case) == read(HERE / 'builds.json')[case]


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('case', choices=CASES)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--play', choices=ROLES)
    mode.add_argument('--audit', choices=ROLES)
    args = cli.parse_args()
    root = args.root.resolve()
    if args.play:
        seed, seconds, _ = CASES[args.case]
        game(root, args.case, args.play, minutes=seconds/60, seed=seed)
    elif args.audit:
        role_report(root, args.case, args.audit, audit=True, study=root, courses=CASES)
    else:
        capture(root,args.case,study=root,courses=CASES,runner=__file__,audit=True,
                builder=lambda dest, _: stage_case(dest,args.case))
