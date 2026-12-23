"""Change only the later recovery reply in each previously recorded steering experiment."""
import argparse
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parents[1]
sys.path.insert(0, str(HEALTH/'right-turn-clearance'))
import race as first

CASES = tuple('life' + str(life) + '-' + duration for life in (1,2) for duration in ('double','triple'))
UP = [['ArrowUp']] * 4
ESCAPE = [['ArrowUp'], ['ArrowRight'], ['ArrowUp'], ['ArrowUp']]
read, save = first.read, first.save


def choice(case):
    original = read(first.HERE/'results.json')['cases']['first-' + case]
    tick = original['request_frame'] + 8
    current = original['approach_programs'][str(tick)]
    assert current in (UP, ESCAPE) and original['eligible']
    return dict(frame=tick, image=original['readings'][str(tick)]['image'], original=current,
                replacement=ESCAPE if current == UP else UP)


def substitution(case):
    change = choice(case)
    return first.substitution(case) + f"""
# Registered recovery comparison. Preserve the preceding steering experiment.
_approach_step = Agent.step

def _one_recovery_reply(self, obs, tools):
    reply = _approach_step(self, obs, tools)
    if obs.frame == {change['frame']} and _picture_digest(obs.image).hexdigest() == {change['image']!r}:
        from gga.protocol import Action
        assert reply.tool == 'sequence' and reply.params == {{'steps': race_key_steps({change['original']!r})}}
        return Action('sequence', {{'steps': race_key_steps({change['replacement']!r})}})
    return reply

Agent.step = _one_recovery_reply
"""


def capture(root, case):
    base = root/'base'
    first.stage(base, notebook_release=first.pins())
    out = root/'evidence'
    identity = first.build_case(base, out, case, substitution)
    assert identity == read(HERE/'builds.json')[case]
    save(out/'builds.json', {'player':identity})
    save(out/'host.json', dict(os=platform.system(),machine=platform.machine(),case=case,stage=read(base/'stage.json')))
    for mode in ('--play','--audit'):
        subprocess.run([sys.executable,__file__,out,case,mode],check=True)


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('case',choices=CASES)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--play',action='store_true')
    mode.add_argument('--audit',action='store_true')
    args=cli.parse_args()
    root=args.root.resolve()
    if args.play:
        first.game(root, first.ROAD, 'player', minutes=2, seed=first.COURSES[first.ROAD][0])
    elif args.audit:
        first.role_report(root, first.ROAD, 'player', audit=True, study=root, courses=first.COURSES)
    else:
        capture(root,args.case)
