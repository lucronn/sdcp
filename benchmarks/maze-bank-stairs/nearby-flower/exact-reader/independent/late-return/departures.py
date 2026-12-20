"""Replay the actual return state machine on the five archived departures."""
import json
from pathlib import Path
import sys
import tarfile
import types

def participant(notebook):
    book = json.loads(notebook.read_bytes())
    cell, = [c for c in book['cells'] if c['id'] == 'agent']
    module = types.ModuleType('late_return_participant')
    module.__file__ = str(notebook.with_name('agent.py'))
    sys.modules[module.__name__] = module
    exec(compile(''.join(cell['source']).split('\n', 1)[1], module.__file__, 'exec'), module.__dict__)
    return module

def replay(module, rows, change=None):
    route = module.BatteryReturn()
    replies = []
    for i, row in enumerate(rows):
        frame = row['frame']
        cells = list(row['maze_tiles'] or '')
        receipt, hud = dict(row['previous']), dict(row.get('hud') or {})
        if change and i == 1:
            field, value = change
            if field == 'frame_gap':
                frame += 4
            elif field == 'board':
                cells[cells.index('.')] = '?'
            elif field in ('floor','nutrients'):
                hud[field] += 1
                hud['score'] = hud['floor'] * hud['nutrients']
            elif field == 'failed_move':
                cells[cells.index('@')] = '.'
            else:
                receipt[field] = value
        route.observe(frame, row['grid_frames'], receipt, cells, hud)
        key = row.get('key')
        if row['tool'] == 'press_key':
            key = route.choose(frame, row['grid_frames'], cells, hud, key)
            replies.append(dict(frame=frame, parent=row['key'], trial=key, walks=route.walks))
    return replies

def verify(module, independent):
    choices = json.loads((independent / 'battery-choices.json').read_text())
    result = []
    seen = set()
    for name, game in choices['games'].items():
        picked = [c for c in game['cases'] if not c['toward'] and c['picture_sha256'] not in seen]
        if not picked:
            continue
        with tarfile.open(independent.parents[2] / name) as archive:
            tape = [json.loads(line) for line in archive.extractfile('turns.jsonl')]
        for case in picked:
            if case['picture_sha256'] in seen: continue
            seen.add(case['picture_sha256'])
            end = case['next_three_arrows']['fourth_arrow_frame']
            rows = [r for r in tape if case['frame'] <= r['frame'] <= end]
            assert rows[0]['image_sha256'] == case['picture_sha256']
            decisions = replay(module, rows)
            assert len(decisions) == 4
            assert all(r['parent'] == r['trial'] for r in decisions[:3])
            tests = []
            if case['next_three_arrows']['nutrients_gained']:
                assert decisions[3]['parent'] == decisions[3]['trial']
            else:
                assert decisions[3]['walks'] == 3 and decisions[3]['parent'] != decisions[3]['trial']
                for field, value in [('ok',False),('replaced',True),('dropped',True),('notice','late'),
                                      ('error','failed'),('tool','skip'),('frame_gap',True),('board',True),
                                      ('nutrients',True),('floor',True),('failed_move',True)]:
                    after = replay(module, rows, (field,value))
                    assert after[-1]['trial'] == after[-1]['parent'], field
                    tests.append(field)
            result.append(dict(date=game['date'], floor=case['floor'], first_picture=rows[0]['image_sha256'],
                               fourth_picture=rows[-1]['image_sha256'], decisions=decisions, invalidation_checks=tests))
    assert len(result)==5
    return result


if __name__ == '__main__':
    if len(sys.argv) == 1:
        import route_helpers as module
        source = Path(__file__).with_name('return_walk.py')
        exec(compile(source.read_text(), str(source), 'exec'), module.__dict__)
        independent = Path(__file__).resolve().parent.parent
    else:
        notebook, independent = (Path(s).resolve() for s in sys.argv[1:])
        module = participant(notebook)
    print(json.dumps(verify(module, independent), indent=2))
