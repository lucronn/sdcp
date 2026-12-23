"""Apply the new refill reading to the two archived camera decisions at 12.8 seconds."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'pictured-car-center'))
from score_ink import recorded_plan


def measure(players, previous):
    sys.path[:0] = [str(previous / 'players' / 'trial'), str(previous / 'players' / 'kit')]
    import agent as earlier

    spec = importlib.util.spec_from_file_location('refill_trial', players / 'trial' / 'agent.py')
    trial = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = trial
    spec.loader.exec_module(trial)
    facts = json.loads((HERE.parent / 'pictured-car-center' / 'f-repeat.json').read_bytes())
    facts = facts['compared_with_mac']['trial']['first_difference']
    rows = {}
    for host, batch in (('mac', 'mac-f'), ('linux', 'f-repeat')):
        values, board = recorded_plan(earlier, previous / batch / 'f-trial', facts[host])
        raw = values['pickups']
        read = trial.race_pickups_under_score(raw)
        old = earlier.track_course(**values)
        new = earlier.track_course(**{**values, 'pickups': read})
        score_box = (0, 0, 64, 32)
        refill_box = (86, 143, 94, 151)
        rows[host] = dict(frame=facts[host]['frame'], image=facts[host]['image'],
                          digit_blue=[m.crop(score_box).histogram()[255] for m in (raw, read)],
                          refill_blue=[m.crop(refill_box).histogram()[255] for m in (raw, read)],
                          earlier_plan=old, filtered_plan=new)
        assert raw.crop(refill_box) == read.crop(refill_box)
        assert read.crop(score_box).getbbox() is None
    assert rows['mac']['filtered_plan'] == rows['linux']['filtered_plan']
    return rows


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('players', type=Path)
    cli.add_argument('previous_archive', type=Path)
    args = cli.parse_args()
    print(json.dumps(measure(args.players.resolve(), args.previous_archive.resolve()), indent=2))
