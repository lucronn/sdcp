"""Reconstruct the selected racer's camera, queued keys and choices on all three lives."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH / 'visible-cap'))
from race_packets import CATALOG, restore


def read(path):
    return json.loads(path.read_bytes())


def records(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def reconstruct(race, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    identity = read(HEALTH / 'road-debris/low-health/builds.json')['trial']
    receipt = read(race / 'practice.json')
    assert sha256((source / 'agent.py').read_bytes()).hexdigest() == identity['agent'] == receipt['source_sha256']
    assert receipt['notebook_sha256'] == identity['notebook']
    assert receipt['practice_racing_layout']['seed'] == 473280
    audit = read(race.parent / 'trial-audit.json')
    assert audit['complete'] and audit['matched'] == 599 and audit['camera_frames'] == 2396

    @lru_cache(maxsize=80)
    def jpeg(key):
        data = (race / 'pictures' / (key + '.jpg')).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    planner = agent.track_course
    driver = agent.Agent()
    catalog = None
    traces = []
    for packet, turn in zip(records(race / 'packets.jsonl'), records(race / 'turns.jsonl'), strict=True):
        catalog = packet.get(CATALOG, catalog)
        obs = SimpleNamespace(**restore(packet, catalog, jpeg))
        assert (obs.frame, packet['image']) == (turn['frame'], turn['image_sha256'])
        row = dict(frame=obs.frame, image=packet['image'], scene=turn['race_screen'],
                   score=turn['race_score'], stripe_color=turn['race_line'])
        def traced(line, hazards, pickups, player, obs, scroll_speed, **kw):
            move = planner(line, hazards, pickups, player, obs, scroll_speed, **kw)
            full_price = (planner(line, hazards, pickups, player, obs, scroll_speed, hit_cost=15, queued_contact=None)
                          if kw['hit_cost'] != 15 else move)
            x, y, health = player
            outside = pickups.copy()
            outside.paste(0, (x-8,y-8,x+9,y+9))
            row.update(player=[x,y,health], center=agent.scoring_stripe_center(line), speed=scroll_speed,
                       moves=list(move), full_price=list(full_price), queued=[next((step['keys'] for step in obs.program
                           if step['start_frame'] <= t < step['end_frame']),[]) for t in range(obs.frame,obs.frame+4)],
                       blue=agent.component_boxes(agent.solid_racing_marks(outside)),
                       orange=agent.road_marks(hazards), **kw)
            return move
        with patch.object(agent, 'track_course', traced):
            result = driver.step(obs, catalog)
        assert [result.tool, result.params] == [turn['tool'], turn['params']]
        row['action'] = [result.tool, result.params]
        traces.append(row)
    assert len(traces) == audit['matched']
    return traces


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('race','source','kit','output'):
        p.add_argument(name,type=Path)
    a = p.parse_args()
    rows = reconstruct(a.race.resolve(),a.source.resolve(),a.kit.resolve())
    a.output.write_text(json.dumps(rows,separators=(',',':')) + '\n')
    print(len(rows),'original decisions reproduced')
