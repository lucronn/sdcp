"""Compare both color masks independently on the participant's final steering pictures."""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

from race import HERE, read, save
sys.path.insert(0, str(HERE.parent / 'pictured-car-center'))
from score_ink import recorded_plan

TICKS = (372, 376, 380)


def load_candidate(trial):
    source = trial / 'agent.py'
    assert sha256(source.read_bytes()).hexdigest() == read(HERE / 'builds.json')['trial']['agent']
    spec = spec_from_file_location('solid_racer', source)
    experiment = module_from_spec(spec)
    sys.modules[spec.name] = experiment
    spec.loader.exec_module(experiment)
    return experiment


def evaluate(race, original, kit, trial):
    sys.path[:0] = [str(original), str(kit)]
    import agent
    experiment = load_candidate(trial)
    rows = {r['frame']: r for r in map(json.loads, (race / 'turns.jsonl').read_bytes().splitlines())}
    result = {}
    for tick in TICKS:
        r = rows[tick]
        fact = dict(frame=tick, image=r['image_sha256'], tool=r['tool'], params=r['params'])
        state, _ = recorded_plan(agent, race, fact)
        hazards, pickups = state['hazards'], state['pickups']
        orange = experiment.solid_racing_marks(hazards)
        blue = experiment.solid_racing_marks(pickups)
        cases = [('original', hazards, pickups), ('orange', orange, pickups),
                 ('blue', hazards, blue), ('both', orange, blue)]
        directions = {name: list(agent.track_course(**{**state, 'hazards': h, 'pickups': p}))
                      for name, h, p in cases}
        keys = ([], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'])
        def action(moves):
            return ['sequence', {'steps': agent.race_key_steps(keys[m] for m in moves)}] if any(moves) else ['skip', {}]
        assert action(directions['original']) == [r['tool'], r['params']]
        result[str(tick)] = dict(frame=tick, image=fact['image'], player=list(state['player']), moves=directions,
            hazard_pixels=[hazards.histogram()[255], orange.histogram()[255]],
            refill_pixels=[pickups.histogram()[255], blue.histogram()[255]],
            original=action(directions['original']), cleaned=action(directions['both']))
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('race', 'original', 'kit', 'trial'):
        p.add_argument(name, type=Path)
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    data = evaluate(*(getattr(a, k).resolve() for k in ('race', 'original', 'kit', 'trial')))
    target = HERE / 'choices.json'
    if a.check:
        assert read(target) == data
    else:
        save(target, data)
