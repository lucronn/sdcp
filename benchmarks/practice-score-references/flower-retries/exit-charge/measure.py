"""Re-read all maze receipts, attempt photographs, paid moves and regular-game control ledgers."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from score import compare, read, score, unpack, write
from regular import circuit

CASES={
    'selected':(HERE.parents[1]/'september-maze.tar.xz','selected','2026-09-14',600),
    'flower_trial':(HERE.parent/'trial.tar.xz','parent','2026-09-14',600),
    'crossing_trial':(HERE/'trial.tar.xz','candidate','2026-09-14',600),
    'independent_selected':(HERE/'other-control.tar.xz','selected','2026-09-16',120),
    'independent_trial':(HERE/'other-trial.tar.xz','candidate','2026-09-16',120),
}


def room(rows,attempts,ordinal,floor):
    first=attempts[ordinal-1]['first_observed_frame']
    last=attempts[ordinal]['first_observed_frame'] if ordinal<len(attempts) else rows[-1]['frame']+4
    turns=[r for r in rows if first<=r['frame']<last and r.get('maze_tiles') and r.get('hud')
           and r['hud']['score']==r['hud']['floor']*r['hud']['nutrients']]
    moves=[]
    for row in turns:
        h,b=row['hud'],row['maze_tiles']
        if h['floor']!=floor:
            if moves:
                return moves,row if h['floor']==floor+1 else None
            continue
        state=(b.index('@'),h['battery'],h['nutrients'])
        picture=(tuple(i for i,c in enumerate(b) if c=='f'),tuple(i for i,c in enumerate(b) if c=='b'))
        if moves and moves[-1]['state']==state:
            moves[-1]['pictures'].add(picture)
        else:
            moves.append(dict(row=row,state=state,pictures={picture}))
    return moves,None


def compact(row):
    return dict(frame=row['frame'],seconds=row['seconds'],**row['hud'],picture=row['image_sha256'])


def price_history(moves,exit_row,start):
    costs=[]
    for index,now in enumerate(moves):
        at,charge,food=now['state']
        nxt=moves[index+1]['row'] if index+1<len(moves) else exit_row
        h=nxt['hud']
        b=now['row']['maze_tiles']
        if h['floor']!=now['row']['hud']['floor']:
            assert abs(b.index('>')%30-at%30)+abs(b.index('>')//30-at//30)==1
            cost=-1
        elif h['nutrients']==food+1:
            assert nxt['maze_tiles'].index('@')==at
            cost=10
        else:
            dest=nxt['maze_tiles'].index('@')
            assert h['nutrients']==food and abs(dest%30-at%30)+abs(dest//30-at//30)<=1
            cost=5 if b[dest]=='b' else -1
        assert h['battery']==min(49,charge+cost)
        start=min(49,start+cost)
        assert start>0
        costs.append(cost)
    return dict(predicted_exit_charge=start,paid_moves=len(costs),catches=costs.count(10),batteries=costs.count(5),costs=costs)


def paid_keys(rows,moves,exit_row):
    offsets={'ArrowUp':-30,'ArrowDown':30,'ArrowLeft':-1,'ArrowRight':1}
    keys=[]
    for i,move in enumerate(moves):
        nxt=moves[i+1]['row'] if i+1<len(moves) else exit_row
        if not nxt:
            break
        at,_,food=move['state']
        old=move['row']['maze_tiles']
        dest=nxt['maze_tiles'].index('@')
        if nxt['hud']['floor']!=move['row']['hud']['floor']:
            destinations={old.index('>')}
        elif dest!=at:
            destinations={dest}
        else:
            symbol='f' if nxt['hud']['nutrients']>food else '#'
            destinations={j for j,c in enumerate(old) if c==symbol}
        index=nxt['frame']//4-1
        allowed=set()
        for turn in range(max(1,index-2),index+1):
            prior,receipt=rows[turn-1],rows[turn]['previous']
            key=prior['params'].get('key')
            if (key in offsets and at+offsets[key] in destinations and receipt.get('ok') is True
                    and receipt.get('tool')==prior['tool']=='press_key' and receipt.get('frame')==rows[turn]['frame']):
                allowed.add(key)
        keys.append(sorted(allowed))
    return keys


def route_evidence(ledgers,attempts):
    old=ledgers['selected']
    new=ledgers['crossing_trial']
    hist,hist_exit=room(old,attempts['selected'],1,5)
    baseline,old_exit=room(old,attempts['selected'],2,5)
    retry,new_exit=room(new,attempts['crossing_trial'],2,5)
    price=price_history(hist,hist_exit,retry[0]['state'][1])
    first_keys=paid_keys(old,hist,hist_exit)
    retry_keys=paid_keys(new,retry,new_exit)
    agreement=0
    for first,second in zip(hist,retry):
        at,_,food=first['state']
        other,_,now=second['state']
        if at!=other or food-hist[0]['state'][2]!=now-retry[0]['state'][2] or not first['pictures'] & second['pictures']:
            break
        agreement+=1
    fork=compare(old,new)['first_different_control']
    ft,nt=old[fork//4-1],new[fork//4-1]
    assert ft['image_sha256']==nt['image_sha256']
    arrivals={}
    for name,rows in ledgers.items():
        if name.startswith('independent'):
            continue
        arrivals[name]={}
        for i in range(len(attempts[name])):
            floors={}
            for f in (5,6,7,8):
                visits,_=room(rows,attempts[name],i+1,f)
                if visits:
                    floors[str(f)]=compact(visits[0]['row'])
            arrivals[name][str(i+1)]=floors
    return dict(historical_entry=compact(hist[0]['row']),historical_exit=compact(hist_exit),
                installed_retry_entry=compact(baseline[0]['row']),installed_retry_exit=compact(old_exit),
                trial_retry_entry=compact(retry[0]['row']),trial_retry_exit=compact(new_exit) if new_exit else None,
                prior_route_price=price,matching_paid_positions_and_occupants=agreement,trial_paid_positions=len(retry),
                prior_paid_keys=first_keys,trial_paid_keys=retry_keys,matching_unique_arrows=sum(
                    one==two and len(one)==1 for one,two in zip(first_keys,retry_keys)),
                first_different_reply=dict(**compact(ft),installed=ft['key'],trial=nt['key']),arrivals=arrivals)


def study(source):
    sys.path.insert(0,str(source.resolve()))
    ids=read(HERE/'identity.json')
    reports,ledgers,attempts={},{},{}
    with TemporaryDirectory() as root:
        for name,(archive,player,day,budget) in CASES.items():
            dest=Path(root)/name
            unpack(archive,dest)
            reports[name],ledgers[name]=score(dest,ids[player],day,budget)
            attempts[name]=read(dest/'practice.json')['maze_attempts']
    old,new=reports['selected'],reports['crossing_trial']
    gates=dict(nine_charge_on_seven=any((a['floor_seven_entry'] or {}).get('battery',0)>=9 for a in new['attempts']),
               floor_eight=new['highest_confirmed_floor']>=8,score_above_both=new['best_score']>max(old['best_score'],reports['flower_trial']['best_score']),
               fewer_depletions=new['floor_seven_depletions']<old['floor_seven_depletions'],
               independent_score=reports['independent_trial']['best_score']>=reports['independent_selected']['best_score'])
    pairs={name:compare(ledgers[first],ledgers[second]) for name,first,second in [
        ('installed_and_trial','selected','crossing_trial'),('previous_and_trial','flower_trial','crossing_trial'),
        ('independent','independent_selected','independent_trial')]}
    old_games=circuit(HERE.parents[1]/'september-circuit.tar.xz',ids['selected'])
    new_games=circuit(HERE/'regular.tar.xz',ids['candidate'])
    regular={}
    for game,(controls,scorecard,gateway,seed) in old_games.items():
        moved,other,raw,new_seed=new_games[game]
        diffs=compare(controls,moved)
        assert seed==new_seed
        regular[game]=dict(**diffs,installed=scorecard['value'],candidate=other['value'],
                           same_scorecard=other==scorecard,same_gateway=gateway==raw)
    gates['regular_games']=all(g['matching_prefix']==149 and g['same_scorecard'] and g['same_gateway'] for g in regular.values())
    return dict(games=reports,pairs=pairs,gates=gates,regular=regular),route_evidence(ledgers,attempts)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    results,proof=study(args.source)
    for name,data in [('results.json',results),('crossing.json',proof)]:
        if args.write:
            write(HERE/name,data)
        else:
            assert read(HERE/name)==data
    print([(k,r['best_score'],r['highest_confirmed_floor'],r['decisions']) for k,r in results['games'].items()])
    print(results['gates'])
