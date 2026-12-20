"""Replay the parent maze component using its opening JPEGs and the recorded resolved boards."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace


def load_player(book, kit, runtime):
    sys.path[:0] = [str(runtime),str(kit)]
    cell, = [c for c in json.loads(book.read_bytes())['cells'] if c['id']=='agent']
    source = ''.join(cell['source']).split('\n',1)[1]
    mod = ModuleType('reserve_trial')
    mod.__file__ = str(runtime/'agent.py')
    sys.modules[mod.__name__] = mod
    exec(compile(source,mod.__file__,'exec'), mod.__dict__)
    return mod


def replay(book, run, official):
    mod = load_player(book, official, run/'notebook')
    navigator = mod.DungeonNavigator()
    info = json.loads((official/'games.json').read_bytes())['games']['blarglike']
    trace = []
    def watch(frame,event,arg):
        if frame.f_code is mod.DungeonNavigator.step.__code__ and event in ('line','return'):
            keys = ('key','first','rescue','turn','budget_move','remaining','redirected')
            sample = {k:frame.f_locals.get(k) for k in keys}
            if not trace or trace[-1]['locals'] != sample:
                trace.append(dict(line=frame.f_lineno,locals=sample))
        return watch
    matches = 0
    for line in (run/'turns.jsonl').open():
        row = json.loads(line)
        f = row['frame']
        if f>1884: break
        obs = SimpleNamespace(frame=f, elapsed_s=row['seconds'], last_action=row['previous'],
                              info=dict(info,width=1600,height=1000,grid_frames=4,fps=20,remaining_s=600-row['seconds']))
        if f<=240:
            obs.image = (run/'opening'/f'{f:05}.jpg').read_bytes()
            assert sha256(obs.image).hexdigest()==row['image_sha256']
        else:
            assert row['maze_tiles'] and row['hud']
            obs.image = bytes.fromhex(row['image_sha256'])
            navigator.last_image = obs.image
            navigator.last_scene = list(row['maze_tiles']),dict(row['hud'])
            navigator.readings.terrain_view = None
        if f==1884: sys.settrace(watch)
        try:
            action = navigator.step(obs)
        finally:
            sys.settrace(None)
        same = (action.tool,action.params)==(row['tool'],row['params'])
        if not same or f==1884:
            assert f==1884 or not same
            return dict(notebook=sha256(book.read_bytes()).hexdigest(),prior_matching=matches,
                        frame=f, board_image_sha256=row['image_sha256'], row_key=row['key'],
                        action=action.params.get('key'), match=same, trace=trace,
                        charge_route=navigator.active_charge_route, learned_target=navigator.room_memory.reserves.target)
        matches+=1
    raise AssertionError('prefix ended before the requested turn')


if __name__=='__main__':
    print(json.dumps(replay(*(Path(a).resolve() for a in sys.argv[1:])),indent=2))
