"""Run the two parent racers with the side check active in selected windows."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
PARENTS = HEALTH / 'racing-side-clearance'
sys.path.insert(0, str(HEALTH / 'last-clear-turn'))
from study import build as build_parents
from pair import capture, check_player, game, read, role_report, save

ROADS = {'open6':669952, 'o':467903}
ROLES = ('release','trial')
CASES = {road+'-'+mode:(seed,120,ROLES[(i+j)%2]) for i,(road,seed) in enumerate(ROADS.items())
         for j,mode in enumerate(('control','switch'))}


def window(road, role):
    cut = read(HERE/'cutoffs.json')[road]['frame']
    op = '>' if role=='release' else '<='
    return f"""
# Apply the same general clearance check in the registered practice window.
_full_side_check = grazes_track_side

def _windowed_side_check(hazards, player, obs, speed, directions):
    return obs.frame {op} {cut} and _full_side_check(hazards, player, obs, speed, directions)

grazes_track_side = _windowed_side_check
"""


def prepare_case(root, case):
    road,mode=case.split('-')
    parents=read(PARENTS/'builds.json')
    wide=(root/'trial/agent.py').read_text()
    identities={}
    for role in ROLES:
        agent=root/role/'agent.py'
        book=root/(role+'.ipynb')
        assert sha256(agent.read_bytes()).hexdigest()==parents[role]['agent']
        assert sha256(book.read_bytes()).hexdigest()==parents[role]['notebook']
        if mode=='switch':
            agent.write_text(wide+window(road,role))
            subprocess.run([sys.executable,'build_submission.py',book],cwd=agent.parent,check=True)
        ident=dict(agent=sha256(agent.read_bytes()).hexdigest(),notebook=sha256(book.read_bytes()).hexdigest())
        check_player(root,role,ident)
        identities[role]=ident
    save(root/'builds.json',identities)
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
