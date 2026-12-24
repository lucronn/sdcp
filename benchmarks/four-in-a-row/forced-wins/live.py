"""Reopen the independent game cameras and receipts for the four live rounds."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from statistics import median
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from review import review


def check(root,study=HERE,*,require_all_turns=True):
    pins=json.loads((study/'players.json').read_bytes())
    games={}
    for course in ('development','transfer'):
        paired={}
        for role in ('release','trial'):
            path=root/(course+'-'+role)
            value=review(path,course)
            native=json.loads((path/'gga_run_details.json').read_bytes())['per_game_results'][0]
            key='released_notebook' if role=='release' else 'trial_notebook'
            assert value['notebook']==pins[key]
            assert value['seconds']==30 and value['drawn']==600
            assert value['replies']+len(value['missing_frames'])==149
            if require_all_turns:
                assert not value['missing_frames']
            assert not value['unresolved'] and not any(value['errors'].values())
            assert native['render_stats']['input_timeouts']==value['organizer_errors']==0 and value['organizer_status']=='ok'
            assert value['confirmed_clicks']==value['player_drops']==value['tools']['click']
            assert value['outcome'] in ('tie','player win','computer win')
            turns=[json.loads(x) for x in (path/'turns.jsonl').read_bytes().splitlines()]
            clicks=[r['relay_ms'] for r in turns if r['tool']=='click']
            paired[role]=dict(notebook=value['notebook'],seed=value['seed'],seconds=value['seconds'],drawn=value['drawn'],
                              turns=value['replies'],result=value['outcome'],terminal_s=value['terminal_frame']/20,
                              confirmed_drops=value['confirmed_clicks'],saved_score=value['saved_score'],
                              median_click_ms=median(clicks),max_click_ms=max(clicks))
            if value['missing_frames']:
                paired[role]['missing_frames']=value['missing_frames']
        assert paired['release']['seed']==paired['trial']['seed']
        games[course]=paired
    return games


if __name__=='__main__':
    result=check(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
    print({k:[(r['result'],r['terminal_s']) for r in v.values()] for k,v in result.items()})
