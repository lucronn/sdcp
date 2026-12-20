"""Replay the original Linux observations in order and time one matching decision."""
import argparse
from functools import wraps
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns, thread_time_ns

from play import TRIAL


def replay(book, runtime, official, turns, pictures, frame):
    notebook = book.read_bytes()
    assert sha256(notebook).hexdigest() == TRIAL
    for cell in json.loads(notebook)['cells']:
        source = cell.get('source') or []
        if source and source[0].startswith('%%writefile ') and source[0].strip().endswith('.py'):
            filename = source[0].strip().split()[1]
            assert (runtime/filename).read_text() == ''.join(source[1:])
    refs = [r for r in map(json.loads,turns.read_text().splitlines()) if r['frame']<=frame]
    assert [r['frame'] for r in refs] == list(range(4,frame+1,4))
    sys.path[:0] = [str(runtime.resolve()),str(official.resolve())]
    import agent
    from gga import protocol
    from kaggle_evaluation.gga.gga_inference_server import _reconstruct_observation

    player = agent.Agent()
    info = json.loads((official/'games.json').read_bytes())['games']['blarglike']
    tools = protocol.tools(1600,1000)
    stages = {}

    def measure(owner, name):
        original = getattr(owner,name)
        totals = stages[name] = dict(calls=0,wall_ns=0,cpu_ns=0)

        @wraps(original)
        def timed(*args, **kwargs):
            wall, cpu = perf_counter_ns(), thread_time_ns()
            reply = original(*args,**kwargs)
            totals['cpu_ns'] += thread_time_ns()-cpu
            totals['wall_ns'] += perf_counter_ns()-wall
            totals['calls'] += 1
            return reply

        setattr(owner,name,timed)

    actions = []
    for row in refs:
        digest = row['image_sha256']
        image = (pictures/(digest+'.jpg')).read_bytes()
        assert sha256(image).hexdigest() == digest
        obs = _reconstruct_observation(dict(
            image=image,frame=row['frame'],elapsed_s=row['seconds'],last_action=row['previous'],
            info=dict(info,fps=row['fps'],grid_frames=row['grid_frames'],width=1600,height=1000,
                      remaining_s=30-row['seconds'])))
        if row['frame']==frame:
            for method in ('dungeon_scene','dungeon_charge_plan','rescue_flower','bank_adjacent_stairs'):
                measure(agent,method)
            for method in ('normalize','read_hud','read_tiles'):
                measure(agent.DungeonReadings,method)
            measure(agent.Agent,'step')
        action = player.step(obs,tools)
        observed = [action.tool,action.params]
        assert observed == [row['tool'],row['params']], (row['frame'],observed,row['params'])
        actions.append([row['frame'],digest,*observed])
    return dict(notebook=TRIAL,frame=frame,picture=refs[-1]['image_sha256'],matched=len(actions),
                actions_sha256=sha256(json.dumps(actions,sort_keys=True).encode()).hexdigest(),
                stages=stages)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('book','runtime','official','turns','pictures'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--frame',type=int,default=512)
    print(json.dumps(replay(**vars(parser.parse_args())),indent=2))
