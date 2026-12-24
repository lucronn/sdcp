"""Verify decisions, opening clock components, applied drops, and the two actual finishes."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from review import review
from play import ORDER


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(x) for x in path.read_bytes().splitlines()]


def game(folder,course,role):
    pins=read(HERE/'players.json')
    r=review(folder,course)
    assert (r['notebook'],r['agent'])==(pins[role+'_notebook'],pins[role+'_agent'])
    turns=lines(folder/'turns.jsonl')
    calls=lines(folder/'notebook/agent-timings.jsonl')
    joined=lines(folder/'decision-timings.jsonl')
    assert len(turns)==len(calls)==len(joined)==r['replies']
    for turn,call,event in zip(turns,calls,joined,strict=True):
        assert turn['frame']==call['frame']==event['frame'] and call['ok']
        gateway,player=turn['gateway_clock'],call['agent_clock']
        assert gateway['session']==player['session']
        clocks=[gateway['request_start_ns'],gateway['request_ready_ns'],player['start_ns'],player['end_ns'],gateway['reply_ns']]
        assert clocks==sorted(clocks)
        chunks=[b-a for a,b in zip(clocks,clocks[1:])]
        labels=['prepare_ns','ready_to_agent_ns','agent_ns','agent_to_return_ns']
        assert all(event['intervals'][label]==value for label,value in zip(labels,chunks,strict=True))
        assert sum(chunks)==event['intervals']['elapsed_ns'] and abs(sum(chunks)/1e6-turn['relay_ms'])<=.000501
        assert call['agent_wall_ns']==chunks[2]
    n,=read(folder/'gga_run_details.json')['per_game_results']
    opening=turns[0]
    assert opening['frame']==4 and opening['tool']=='click'
    native=turns[1]['previous']
    expected_drop=r['moves'][0]
    assert expected_drop['side']=='player' and expected_drop['click_frame']==opening['frame']
    start=dict(jpeg=opening['image_sha256'],point=opening['params'],column=expected_drop['column']+1,
               elapsed_ms=opening['relay_ms'],received_frame=native['received_frame'],run_frame=native['run_frame'],
               next_turn=turns[1]['frame'],cpu_ms=calls[0]['agent_thread_cpu_ns']/1e6,
               intervals_ms={k.removesuffix('_ns'):v/1e6 for k,v in joined[0]['intervals'].items()
                             if k in ('prepare_ns','ready_to_agent_ns','agent_ns','agent_to_return_ns')})
    all_inputs=r['confirmed_clicks']==r['player_drops']==r['tools'].get('click') and native['ok'] and not r['unresolved']
    win=r['outcome']=='player win'
    split=None
    if course=='development':
        decision=r['moves'][16] if len(r['moves'])>=17 else {}
        chose=[t for t in turns if t['frame']==decision.get('click_frame')]
        if len(chose)==1:
            t,=chose
            split=dict(frame=t['frame'],image=t['image_sha256'],column=decision['column']+1,click=t['params'])
        witness=read(HERE.parent/'live.json')['change']
        win=win and split is not None and split['column']==5 and split['image']==witness['picture']
    passed=bool(win and all_inputs and r['drawn']==600 and r['seconds']==30 and r['replies']==149
                and not r['missing_frames'] and not any(r['errors'].values()) and r['organizer_errors']==0
                and r['organizer_status']=='ok' and n['render_stats']['input_timeouts']==0)
    return dict(notebook=r['notebook'],agent=r['agent'],seed=r['seed'],outcome=r['outcome'],
                terminal_s=r['terminal_frame']/20 if r['terminal_frame'] else None,opening=start,drop_17=split,
                turns=r['replies'],drawn=r['drawn'],seconds=r['seconds'],timeouts=n['render_stats']['input_timeouts'],
                missing_frames=r['missing_frames'],errors=r['errors'],clicks=r['tools'].get('click',0),
                confirmed_drops=r['confirmed_clicks'],saved_score=r['saved_score'],passes=passed)


def audit(root):
    diagnostic=game(root/'diagnostic-canvas','transfer','parent')
    rows=[]
    for index,(course,role) in enumerate(ORDER,1):
        name=f'{index:02}-{course}-{role}'
        code=read(root/'games'/(name+'.status.json'))['exit_code']
        result=game(root/'games'/name,course,role)
        rows.append(dict(name=name,role=role,course=course,exit_code=code,**result))
    for course in ('transfer','development'):
        games=[r for r in rows if r['course']==course]
        assert len({r['opening']['jpeg'] for r in games})==len({r['seed'] for r in games})==1
    timing={}
    for role in ('parent','trial'):
        rows_for_role=[g for g in rows if g['role']==role and g['course']=='transfer']
        assert len(rows_for_role)==3
        timing[role]=dict(relay_ms=median(g['opening']['elapsed_ms'] for g in rows_for_role),
                          agent_ms=median(g['opening']['intervals_ms']['agent'] for g in rows_for_role))
    return dict(diagnostic=diagnostic,attempts=rows,canvas_median=timing,
                trial_passed=all(g['passes'] and g['exit_code']==0 for g in rows if g['role']=='trial'),
                lower_live_median=timing['trial']['relay_ms']<timing['parent']['relay_ms'])


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('originals',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    report=audit(args.originals)
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(report['canvas_median'],report['trial_passed'],report['lower_live_median'])
