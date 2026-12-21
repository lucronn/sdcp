"""Read the score pictures, video receipts and every scheduled reply from the normal gateway."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from regular import circuit
from score import compare, read, score, unpack, write

BOARDS = {
    'december': ('2026-12-11', 'retention-2026-12-11.tar.xz', 1260),
    'september': ('2026-09-14', 'trial.tar.xz', 902),
    'june': ('2026-06-08', 'retention-2026-06-08.tar.xz', 1911),
    'later-december': ('2026-12-21', 'retention-2026-12-21.tar.xz', 1566),
}
OLDER_DECEMBER = (HERE.parents[3] / 'maze-bank-stairs/nearby-flower/exact-reader/independent'
                  / 'exit-reserve/short-rescue/three-move-detour/food-value/december-11-candidate.tar.xz')


def check_archive(archive, root, identity, date, duration):
    unpack(archive, root)
    return score(root, identity, date, duration)


def pictured_route(rows, attempts):
    routes=[]
    for i,attempt in enumerate(attempts):
        start=attempt['first_observed_frame']
        stop=attempts[i+1]['first_observed_frame'] if i+1<len(attempts) else rows[-1]['frame']+4
        states=[]
        for row in rows:
            if not start<=row['frame']<stop or not row.get('maze_tiles') or not row.get('hud'):
                continue
            hud=row['hud']
            if hud['score']!=hud['floor']*hud['nutrients'] or hud['battery']<=0:
                continue
            state=(hud['floor'],row['maze_tiles'].index('@'),hud['nutrients'],hud['battery'])
            if not states or states[-1][0]!=state:
                states.append((state,row['seconds']))
        routes.append(states)
    return routes


def route_comparison(old, new, old_dir, new_dir):
    a=pictured_route(old,read(old_dir/'practice.json')['maze_attempts'])
    b=pictured_route(new,read(new_dir/'practice.json')['maze_attempts'])
    report=[]
    for index,(before,after) in enumerate(zip(a,b),1):
        matched=next((i for i,(x,y) in enumerate(zip(before,after)) if x[0]!=y[0]),min(len(before),len(after)))
        row=dict(attempt=index, before=len(before), after=len(after), matching_prefix=matched)
        if matched:
            row.update(older_clock=before[matched-1][1],trial_clock=after[matched-1][1])
        if matched<min(len(before),len(after)):
            row.update(next_older=list(before[matched][0]),next_trial=list(after[matched][0]))
        report.append(row)
    return report


def regular_games(ids):
    old = circuit(HERE.parent / 'regular.tar.xz', ids['parent'])
    new = circuit(HERE / 'regular.tar.xz', ids['candidate'])
    result = {}
    for game, (rows, card, gateway, seed) in old.items():
        trial, new_card, new_gateway, new_seed = new[game]
        assert new_seed == seed
        comparison = compare(rows, trial)
        result[game] = dict(comparison=comparison, before=card['value'], after=new_card['value'],
                            equal=(card == new_card and gateway == new_gateway and comparison['matching_prefix'] == 149))
    return result


def earlier_december(folder, trial):
    from agent import _waypoint_charge
    from dungeon_movement import pictured_hud
    unpack(OLDER_DECEMBER, folder)
    receipt=read(folder/'practice.json')
    turns=list(map(json.loads,(folder/'turns.jsonl').read_text().splitlines()))
    assert receipt['practice_date']=='2026-12-11' and receipt['game_s']==600
    assert [r['frame'] for r in turns]==list(range(4,12000,4))
    assert not any(receipt[k] for k in ('agent_errors','dropped','refused','wall_capped_s'))
    peak=max((a['peak'] for a in receipt['maze_attempts'] if a['peak']),key=lambda p:p['score'])
    jpeg=(folder/peak['image']).read_bytes()
    assert sha256(jpeg).hexdigest()==peak['sha256']==turns[peak['frame']//4-1]['image_sha256']
    assert pictured_hud(jpeg)=={k:peak[k] for k in ('score','floor','nutrients','battery')}
    comparison=compare(turns,trial)
    trace=read(HERE/'archive.json')['december-earlier']
    assert comparison['matching_prefix']==trace['matching_turns']
    assert comparison['first_different_control']==trace['frame']
    i=trace['frame']//4-1
    assert turns[i]['image_sha256']==trial[i]['image_sha256']
    fork=read(HERE/'junction-fork.json')['turns'][-1]
    assert fork['frame']==trace['frame'] and fork['state'][3]==trial[i]['hud']['battery']
    assert fork['actual']==trial[i]['params']['key'] and fork['budget_move']==turns[i]['params']['key']
    board=trial[i]['maze_tiles']
    walls=bytes(c=='#' for c in board)
    batteries=tuple(n for n,c in enumerate(board) if c=='b')
    at,stairs=board.index('@'),board.index('>')
    charge=trial[i]['hud']['battery']
    remaining=_waypoint_charge(walls,batteries,at,stairs,charge)[0]
    assert remaining==fork['stationary_now']
    offset={'ArrowLeft':-1,'ArrowRight':1,'ArrowUp':-30,'ArrowDown':30}[fork['budget_move']]
    ordinary=at+offset
    assert board[ordinary]=='.'
    after_ordinary=_waypoint_charge(walls,batteries,ordinary,stairs,charge-1)[0]
    return dict(high=peak['score'],comparison=comparison,frame=trace['frame'],seconds=turns[i]['seconds'],
                previous_key=turns[i]['params']['key'],trial_key=trial[i]['params']['key'],
                picture=trial[i]['image_sha256'],charge=trial[i]['hud']['battery'],floor=trial[i]['hud']['floor'],
                reserve=fork['outgoing_target'],stationary_exit_estimate=remaining,ordinary_exit_estimate=after_ordinary,
                recalled_exit_estimate=fork['recalled_now'])


def movement(selected, trial):
    from agent import dungeon_scene

    out = []
    with TemporaryDirectory() as tmp:
        pictures = Path(tmp)
        unpack(HERE / 'corridor-pictures.tar.xz', pictures)
        for frame in range(2824, 2853, 4):
            moment = {}
            for role, rows in [('selected', selected), ('trial', trial)]:
                row = rows[frame // 4 - 1]
                jpeg = (pictures / role / f'{frame:05d}.jpg').read_bytes()
                digest = sha256(jpeg).hexdigest()
                assert digest == row['image_sha256']
                board, hud = dungeon_scene(jpeg)
                assert ''.join(board) == row['maze_tiles'] and hud == row['hud']
                receipt = rows[frame // 4]['previous']
                assert receipt['frame'] == frame + 4 and receipt['tool'] == row['tool'] and receipt['ok']
                assert not any(receipt.get(k) for k in ('error', 'dropped', 'notice', 'replaced'))
                moment[role] = dict(at=board.index('@'), charge=hud['battery'], food=hud['nutrients'],
                                    key=row['params'].get('key',row['tool']), picture=digest)
            out.append(dict(frame=frame, seconds=frame/20, **moment))
    selected_trace = read(HERE / 'selected-fork.json')['turns']
    earlier_trace = read(HERE / 'earlier-fork.json')['turns']
    remembered = next(t for t in selected_trace if t['frame'] == 2828)
    second, middle, end = remembered['eligible_second']
    assert [x[0] for x in remembered['remembered'][:2]] == [remembered['actual'], second]
    assert next(t for t in earlier_trace if t['frame'] == 2832)['actual'] == second
    assert out[2]['trial']['key'] == second and out[2]['selected']['key'] == 'skip'
    assert out[3]['selected']['at'] == out[3]['trial']['at'] == middle
    assert out[4]['trial']['at'] == out[5]['selected']['at'] == end
    assert out[4]['selected']['at'] == middle
    return dict(pictures=out, first_arrow=remembered['actual'], second_arrow=second,
                first_landing=middle, second_landing=end, selected_arrival=out[5]['seconds'],
                trial_arrival=out[4]['seconds'])


def measure(source):
    sys.path.insert(0, str(source))
    ids = read(HERE / 'identity.json')
    archived = read(HERE / 'archive.json')
    boards = {}
    comparisons = {}
    gates = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for game, (day, previous, target) in BOARDS.items():
            a, old = check_archive(HERE.parent / previous, root / (game+'-old'), ids['parent'], day, 600)
            b, new = check_archive(HERE / (game+'.tar.xz'), root / game, ids['candidate'], day, 600)
            comparison = compare(old, new)
            trace = archived[{'december':'december-selected','september':'september-selected',
                              'june':'june-selected','later-december':'later-selected'}[game]]
            assert trace['notebook'] == ids['candidate']
            assert trace.get('frame') == comparison['first_different_control']
            assert trace['matching_turns'] == comparison['matching_prefix']
            boards[game] = dict(before=a, after=b, target=target)
            boards[game]['routes']=route_comparison(old,new,root/(game+'-old'),root/game)
            comparisons[game] = comparison
            gates[game] = b['best_score'] >= target and (game!='september' or b['highest_confirmed_floor'] >= 8)
            if game=='december':
                passage = movement(old,new)
                older = earlier_december(root/'earlier-december',new)
                assert older['high']==target
                for tag, identity, reference in [('control','parent',old),('repeat','candidate',new)]:
                    short, rows = check_archive(HERE / (tag+'.tar.xz'),root / tag,ids[identity],day,148.8)
                    comparisons[tag]=compare(reference,rows)
                    assert comparisons[tag]['matching_prefix']==short['decisions']
        a, old = check_archive(HERE.parent / 'other-trial.tar.xz', root/'independent-old', ids['parent'], '2026-09-16', 120)
        b, new = check_archive(HERE / 'independent.tar.xz', root/'independent', ids['candidate'], '2026-09-16', 120)
        boards['independent'] = dict(before=a, after=b)
        comparisons['independent']=compare(old,new)
    regular=regular_games(ids)
    gates['regular']=all(val['equal'] for val in regular.values())
    return dict(boards=boards, comparisons=comparisons, corridor=passage, earlier_december=older,
                regular=regular, gates=gates)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--write', action='store_true')
    args=parser.parse_args()
    result=measure(args.source.resolve())
    if args.write:
        write(HERE/'results.json',result)
    else:
        assert result == read(HERE/'results.json')
    for game, r in result['boards'].items():
        print(game,r['before']['best_score'],r['after']['best_score'],r['after']['decisions'])
    print(result['gates'])
