"""Re-evaluate the puzzle policy on each native picture and measure visible board rotations."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace

from records import HERE, read, save, timeline


def replay(root, source, role, *, kit=None):
    sys.path.insert(0,str(source))
    if kit:
        sys.path.insert(1,str(kit))
    import agent
    identity = read(HERE/('turns/builds.json' if role=='steering' else 'builds.json'))['release' if role=='release' else 'trial']
    assert Path(agent.__file__).resolve() == (source/'agent.py').resolve()
    assert sha256((source/'agent.py').read_bytes()).hexdigest() == identity['agent']
    if role == 'steering':
        from hexagon import read_board
    objects = root/'pictures'
    @lru_cache(maxsize=48)
    def jpeg(key):
        data = (objects/(key+'.jpg')).read_bytes()
        assert sha256(data).hexdigest() == key
        return data
    def stacks(key):
        board = read_board(agent.game_thumbnail(jpeg(key),256),agent.component_boxes)
        return board[0] if board else None
    records = {}
    for name in read(root/'index.json')['runs']:
        if name.split('/')[-1] != role:
            continue
        folder = root/name
        packets, frames = timeline(folder)
        import json
        turns = [json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
        info = packets[0]['info']
        policy = agent.UnfamiliarGame()
        changes = []
        for i,(p,t) in enumerate(zip(packets,turns,strict=True)):
            obs=SimpleNamespace(image=jpeg(p['image']), elapsed_s=p['seconds'], frame=p['frame'], info=info,
                                held=p['held'], frames=[(seconds,jpeg(k)) for seconds,k in p['recent']])
            tool,params=policy.decide(obs)
            assert (tool,params) == (t['tool'],t['params']), (name,p['frame'],tool,params,t)
            if tool!='press_key' or role!='steering':
                continue
            prior=stacks(p['image'])
            assert prior is not None
            ack = turns[i+1]['previous'] if i+1<len(turns) else None
            item=dict(frame=p['frame'],key=params['key'],accepted=bool(ack and ack['ok'] and ack['tool']==tool))
            changes.append(item)
            if not item['accepted']:
                continue
            # Use the first uniquely rotated stack sequence before the next requested turn.
            next_turn=next((r['frame'] for r in turns[i+1:] if r['tool']=='press_key'),p['frame']+18)
            for tick in range(ack['run_frame']+1,min(next_turn,p['frame']+18)):
                if tick not in frames:
                    continue
                after=stacks(frames[tick])
                matches=[shift for shift in range(6) if prior[-shift:]+prior[:-shift]==after]
                if len(matches)==1 and matches[0]!=0:
                    item.update(pictured_at=tick,side_shift=matches[0],before=p['image'],after=frames[tick])
                    break
        records[name]=dict(matching=len(turns),rotations=changes)
    return records


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('recordings',type=Path)
    cli.add_argument('source',type=Path)
    cli.add_argument('role',choices=('release','start','steering'))
    cli.add_argument('--kit',type=Path)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    data=replay(args.recordings.resolve(),args.source.resolve(),args.role,kit=args.kit)
    output=HERE/('replay-'+args.role+'.json')
    if args.check:
        assert data==read(output)
    else:
        save(output,data)
    print({name:(r['matching'],len(r['rotations'])) for name,r in data.items()})
