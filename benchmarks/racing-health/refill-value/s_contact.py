"""Read the revised racer's final pictures and queued steering before its only crash."""
import argparse
import json
from pathlib import Path
import sys

from study import HERE
from pair import read
sys.path.insert(0, str(HERE.parent/'pictured-car-center'))
from score_ink import recorded_plan


def inspect_crash(root, players):
    sys.path[:0] = [str(players/'trial'), str(players/'kit')]
    import agent
    race = root/'s'/'s-trial'
    audit = read(root/'s'/'trial-audit.json')
    crash, = audit['crash_frames']
    def before_crash(role):
        stream = root/'s'/('s-'+role)/'turns.jsonl'
        return [r for r in map(json.loads, stream.read_bytes().splitlines()) if r['frame'] < crash]

    turns = before_crash('trial')
    reader = before_crash('reader')
    keys = ('frame','image_sha256','tool','params')
    assert all(all(a[k] == b[k] for k in keys) for a, b in zip(turns,reader,strict=True))
    assert audit['crash_frames'] == read(root/'s'/'reader-audit.json')['crash_frames']
    rows = []
    for turn in turns:
        frame = turn['frame']
        if not crash-33 <= frame < crash:
            continue
        fact = dict(frame=frame, image=turn['image_sha256'], tool=turn['tool'], params=turn['params'])
        values, _ = recorded_plan(agent, race, fact)
        if not values:
            rows.append(dict(**fact, player=None))
            continue
        car = values['player']
        queued = agent.queued_track_contact(values['hazards'], car, values['obs'], values['scroll_speed'])
        rows.append(dict(**fact, player=list(car), health=car[2], stripe=agent.scoring_stripe_center(values['line']),
                         picked_program=agent.track_course(**values), scroll_speed=values['scroll_speed'],
                         queued=values['obs'].program, contact_phase_after_queued=queued[2]))
    return dict(crash_frame=crash, same_camera_and_controls=len(turns), rows=rows)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('races', type=Path)
    cli.add_argument('players', type=Path)
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    output = inspect_crash(a.races.resolve(),a.players.resolve())
    if a.check:
        assert output == read(HERE/'s-contact.json')
    else:
        (HERE/'s-contact.json').write_text(json.dumps(output,indent=2)+'\n')
